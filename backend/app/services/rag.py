"""轻量级 RAG 知识库检索。

- 加载 knowledge/*.md 并按 Markdown 标题分块
- 检索：向量相似度（DashScope embedding）优先，关键词重合度兜底
- 输出 Top-K 片段供智能体参考，回答可溯源
"""
from __future__ import annotations

import logging
import math
import re
import threading
from pathlib import Path

import numpy as np

from ..config import KNOWLEDGE_DIR, RAG_TOP_K
from .llm import embed

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """线程安全的简易知识库。"""

    def __init__(self, knowledge_dir: Path = KNOWLEDGE_DIR):
        self.knowledge_dir = Path(knowledge_dir)
        self._lock = threading.Lock()
        self._chunks: list[dict] = []  # {source, title, text}
        self._embeddings: list[list[float]] = []
        self._keywords: list[set[str]] = []
        self.load()

    # -- 加载与分块 -----------------------------------------------------
    def load(self) -> None:
        chunks: list[dict] = []
        for md in sorted(self.knowledge_dir.glob("*.md")):
            chunks.extend(self._split_markdown(md))
        with self._lock:
            self._chunks = chunks
            self._build_index(chunks)

    @staticmethod
    def _split_markdown(md: Path) -> list[dict]:
        """按标题（# / ## / ###）分块。"""
        text = md.read_text(encoding="utf-8")
        blocks: list[dict] = []
        current_title = md.stem
        buffer: list[str] = []
        for line in text.splitlines():
            if re.match(r"^#{1,3}\s", line):
                if buffer:
                    body = "\n".join(buffer).strip()
                    if body:
                        blocks.append(
                            {"source": md.stem, "title": current_title, "text": body}
                        )
                current_title = re.sub(r"^#{1,3}\s*", "", line).strip()
                buffer = []
            else:
                buffer.append(line)
        if buffer:
            body = "\n".join(buffer).strip()
            if body:
                blocks.append({"source": md.stem, "title": current_title, "text": body})
        # 过短的片段丢弃
        return [b for b in blocks if len(b["text"]) >= 15]

    def _build_index(self, chunks: list[dict]) -> None:
        texts = [c["text"][:400] for c in chunks]
        embs = embed(texts)
        if embs and len(embs) == len(texts):
            self._embeddings = embs
        else:
            self._embeddings = []
        # 关键词表：中文按滑动 bigram，确保短查询可命中
        self._keywords = [self._tokenize(c["text"]) for c in chunks]

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        chars = re.findall(r"[\u4e00-\u9fa5]", text)
        if len(chars) < 2:
            return set(chars)
        return {chars[i] + chars[i + 1] for i in range(len(chars) - 1)}

    # -- 检索 -----------------------------------------------------------
    def search(self, query: str, top_k: int = RAG_TOP_K) -> list[dict]:
        if not self._chunks:
            return []
        scores: list[tuple[float, int]] = []

        # 1) 语义相似度
        q_emb = embed([query])
        if q_emb and self._embeddings:
            q_vec = np.array(q_emb[0], dtype=np.float32)
            mat = np.array(self._embeddings, dtype=np.float32)
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms[norms == 0] = 1
            sims = (mat @ q_vec) / (norms.ravel() * max(np.linalg.norm(q_vec), 1e-8))
            for i, s in enumerate(sims):
                scores.append((float(s), i))
        else:
            # 2) 关键词重合度兜底
            q_tokens = self._tokenize(query)
            if not q_tokens:
                q_tokens = set(re.findall(r"[\u4e00-\u9fa5]", query))
            for i, kws in enumerate(self._keywords):
                overlap = len(q_tokens & kws)
                if overlap > 0:
                    scores.append(
                        (overlap / math.sqrt(max(len(q_tokens), 1)), i)
                    )
        if not scores:
            # 再兜底一次：如果查询非常短，允许按简单关键词子串命中
            query_tokens = re.findall(r"[\u4e00-\u9fa5]{1,4}", query)
            for i, chunk in enumerate(self._chunks):
                if any(tok and tok in chunk["text"] for tok in query_tokens):
                    scores.append((0.1, i))
            if not scores:
                return []
        scores.sort(key=lambda x: x[0], reverse=True)
        picked = [i for _, i in scores[:top_k] if self._chunks[i]]
        return [
            {"source": self._chunks[i]["source"], "title": self._chunks[i]["title"], "text": self._chunks[i]["text"]}
            for i in picked
        ]

    def format_context(self, hits: list[dict]) -> str:
        parts = []
        for h in hits:
            parts.append(f"【来源：{h['source']} · {h['title']}】\n{h['text']}")
        return "\n\n".join(parts)


# 全局单例
_kb: KnowledgeBase | None = None


def get_knowledge_base() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb


def reload_knowledge_base() -> KnowledgeBase:
    """热加载知识库（清空缓存并重新加载所有 md 文件）。"""
    global _kb
    if _kb is not None:
        _kb.load()
    else:
        _kb = KnowledgeBase()
    return _kb
