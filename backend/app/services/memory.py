"""会话记忆管理（默认 SQLite 持久化，可配置为内存模式）。

按 session_id 保存消息历史与用户画像（工种、岗位、关注点），
支撑多轮对话的个性化与 AI 协同迭代。

配置：
  SESSION_STORE=memory  # 使用内存存储（测试/开发）
  SESSION_STORE=sqlite   # 使用 SQLite 持久化（默认，生产）
"""
from __future__ import annotations

import os
import re
import threading
import time
from collections import deque

from ..config import MAX_HISTORY_ROUNDS, SESSION_TTL_MINUTES


class InMemorySessionStore:
    def __init__(self, max_rounds: int = MAX_HISTORY_ROUNDS, ttl_minutes: int = SESSION_TTL_MINUTES):
        self.max_rounds = max_rounds
        self.ttl = ttl_minutes * 60
        self._lock = threading.Lock()
        self._sessions: dict[str, dict] = {}

    def _prune(self) -> None:
        now = time.time()
        expired = [sid for sid, s in self._sessions.items() if now - s["updated_at"] > self.ttl]
        for sid in expired:
            self._sessions.pop(sid, None)

    def get_session(self, session_id: str) -> dict:
        with self._lock:
            self._prune()
            now = time.time()
            s = self._sessions.get(session_id)
            if s is None:
                s = {
                    "id": session_id,
                    "messages": deque(maxlen=self.max_rounds * 2),
                    "profile": {},  # 工友画像：工种/岗位/关注点
                    "created_at": now,
                    "updated_at": now,
                }
                self._sessions[session_id] = s
            s["updated_at"] = now
            return s

    def add(self, session_id: str, role: str, content: str) -> None:
        s = self.get_session(session_id)
        with self._lock:
            s["messages"].append({"role": role, "content": content})
            s["updated_at"] = time.time()

    def history(self, session_id: str, as_list: bool = True) -> list[dict]:
        s = self.get_session(session_id)
        with self._lock:
            msgs = list(s["messages"])
        return msgs if as_list else list(s["messages"])

    def profile(self, session_id: str) -> dict:
        return self.get_session(session_id)["profile"]

    def update_profile(self, session_id: str, **fields) -> None:
        s = self.get_session(session_id)
        with self._lock:
            s["profile"].update(fields)
            s["updated_at"] = time.time()

    def extract_profile(self, session_id: str, text: str) -> None:
        """从用户发言中提取工种画像。"""
        job_map = {
            "电工": "电工", "焊工": "焊工", "架子工": "架子工", "塔吊": "塔吊司机",
            "塔吊司机": "塔吊司机", "木工": "木工", "钢筋工": "钢筋工", "泥工": "泥工",
            "油漆工": "油漆工", "防水工": "防水工", "信号工": "信号工",
        }
        for kw, job in job_map.items():
            if kw in text:
                self.update_profile(session_id, job=job)
                return
        # 如未匹配到工种，尝试从上下文推断（可扩展）
        if any(w in text for w in ["工地", "项目", "现场", "施工"]):
            self.update_profile(session_id, scene="施工现场")

    def clear(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)


# 类型别名：向后兼容
SessionStore = InMemorySessionStore

# 全局单例
_store: SessionStore | None = None


def get_store() -> SessionStore:
    """获取会话存储实例（默认 SQLite 持久化，可通过 SESSION_STORE=memory 切回内存）。"""
    global _store
    if _store is None:
        store_type = os.getenv("SESSION_STORE", "sqlite").lower()
        if store_type == "memory":
            _store = InMemorySessionStore()
        else:
            from .persistence import SQLiteSessionStore
            _store = SQLiteSessionStore()
    return _store
