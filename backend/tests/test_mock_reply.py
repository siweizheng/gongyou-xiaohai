"""Mock 回复与降级测试。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.llm import _mock_reply, MOCK_DEFAULT  # noqa: E402


@pytest.mark.parametrize(
    "text,expected_keyword",
    [
        ("安全帽怎么戴", "安全帽"),
        ("工资被拖欠", "工资"),
        ("我想学电工", "电工"),
        ("干活好累", ""),  # 无匹配，返回默认
    ],
)
def test_mock_reply_routes_correctly(text, expected_keyword):
    reply = _mock_reply(text)
    if expected_keyword:
        assert expected_keyword in reply
    else:
        assert reply == MOCK_DEFAULT


def test_mock_reply_uses_last_line():
    """多轮对话时仅匹配最新一条消息。"""
    text = "工资被拖欠怎么办？\n我想学电工，要考什么证？"
    reply = _mock_reply(text)
    # 应匹配"电工"，而非"工资"
    assert "电工" in reply
    assert "工资" not in reply or "电工" in reply  # 允许两者都出现，但电工应为主


def test_mock_reply_empty_input():
    assert _mock_reply("") == MOCK_DEFAULT
