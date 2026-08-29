"""SQLite 持久化存储：会话记忆 + 工友画像。

提供与 memory.InMemorySessionStore 相同接口的 SQLite 实现，
支持重启后对话不丢失，适合生产环境。
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from ..config import BASE_DIR

# SQLite 文件路径
DB_PATH = BASE_DIR / "sessions.db"


@contextmanager
def _get_conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _init_db():
    """初始化数据库表结构。"""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                profile_json TEXT NOT NULL DEFAULT '{}',
                messages_json TEXT NOT NULL DEFAULT '[]',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON sessions(updated_at)
        """)


class SQLiteSessionStore:
    """SQLite 实现的会话存储，接口与 InMemorySessionStore 完全一致。"""

    def __init__(self, max_rounds: int = 8, ttl_minutes: int = 60):
        self.max_rounds = max_rounds
        self.ttl = ttl_minutes * 60
        _init_db()
        self._lock = threading.Lock()

    def _prune(self) -> None:
        now = time.time()
        with _get_conn() as conn:
            conn.execute(
                "DELETE FROM sessions WHERE updated_at < ?",
                (now - self.ttl,),
            )

    def get_session(self, session_id: str) -> dict:
        with self._lock:
            self._prune()
            now = time.time()
            with _get_conn() as conn:
                row = conn.execute(
                    "SELECT profile_json, messages_json, created_at FROM sessions WHERE id = ?",
                    (session_id,),
                ).fetchone()
            if row is None:
                s = {
                    "id": session_id,
                    "messages": [],
                    "profile": {},
                    "created_at": now,
                    "updated_at": now,
                }
                self._save_session(s)
                return s
            return {
                "id": session_id,
                "messages": json.loads(row["messages_json"]),
                "profile": json.loads(row["profile_json"]),
                "created_at": row["created_at"],
                "updated_at": now,
            }

    def _save_session(self, s: dict) -> None:
        with _get_conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO sessions (id, profile_json, messages_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    s["id"],
                    json.dumps(s["profile"], ensure_ascii=False),
                    json.dumps(s["messages"], ensure_ascii=False),
                    s["created_at"],
                    s["updated_at"],
                ),
            )

    def add(self, session_id: str, role: str, content: str) -> None:
        s = self.get_session(session_id)
        with self._lock:
            s["messages"].append({"role": role, "content": content})
            if len(s["messages"]) > self.max_rounds * 2:
                s["messages"] = s["messages"][-self.max_rounds * 2:]
            s["updated_at"] = time.time()
            self._save_session(s)

    def history(self, session_id: str, as_list: bool = True) -> list[dict]:
        s = self.get_session(session_id)
        return list(s["messages"]) if as_list else s["messages"]

    def profile(self, session_id: str) -> dict:
        s = self.get_session(session_id)
        return s["profile"]

    def update_profile(self, session_id: str, **fields) -> None:
        s = self.get_session(session_id)
        with self._lock:
            s["profile"].update(fields)
            s["updated_at"] = time.time()
            self._save_session(s)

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
        if any(w in text for w in ["工地", "项目", "现场", "施工"]):
            self.update_profile(session_id, scene="施工现场")

    def clear(self, session_id: str) -> None:
        with _get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
