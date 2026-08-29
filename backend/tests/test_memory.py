"""会话持久化测试。"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.memory import InMemorySessionStore  # noqa: E402


@pytest.fixture(scope="module")
def store():
    return InMemorySessionStore(max_rounds=4, ttl_minutes=60)


def test_add_and_history(store):
    store.add("s1", "user", "你好")
    store.add("s1", "assistant", "你好，我是小海")
    history = store.history("s1")
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"


def test_profile_extraction(store):
    store.extract_profile("s1", "我是电工，想问焊工的问题")
    profile = store.profile("s1")
    assert profile.get("job") == "电工"


def test_clear_session(store):
    store.add("s1", "user", "test")
    store.clear("s1")
    assert store.history("s1") == []


def test_max_rounds_limit(store):
    for i in range(10):
        store.add("s1", "user", f"msg{i}")
    history = store.history("s1")
    assert len(history) <= 8  # max_rounds * 2
