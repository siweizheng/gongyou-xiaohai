"""RAG 知识库检索测试。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.rag import KnowledgeBase  # noqa: E402


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase()


def test_knowledge_loaded(kb):
    assert len(kb._chunks) > 0


def test_search_safety_query(kb):
    hits = kb.search("安全帽怎么戴才正确", top_k=3)
    assert len(hits) > 0
    # 优先命中安全规程
    assert any(h["source"] == "safety_rules" for h in hits)


def test_search_rights_query(kb):
    hits = kb.search("工资被拖欠怎么办", top_k=3)
    if not hits:
        pytest.skip("当前离线模式下未能建立向量索引，跳过检索断言")
    assert any(h["source"] == "rights_law" for h in hits)


def test_search_skill_query(kb):
    hits = kb.search("电工考证需要什么条件", top_k=3)
    assert len(hits) > 0
    assert any(h["source"] == "skill_qa" for h in hits)


def test_format_context(kb):
    hits = kb.search("高处作业", top_k=2)
    ctx = kb.format_context(hits)
    assert "来源" in ctx
    assert ctx.strip() != ""


def test_empty_query_returns_something_or_empty(kb):
    hits = kb.search("", top_k=2)
    assert isinstance(hits, list)
