"""意图路由测试：关键词路由应正确分发到五大智能体。"""
import sys
from pathlib import Path

import pytest

# 确保可导入 backend 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.orchestrator import Orchestrator  # noqa: E402


@pytest.fixture(scope="module")
def orch():
    return Orchestrator()


@pytest.mark.parametrize(
    "text,expected",
    [
        ("安全帽怎么戴", "safety"),
        ("发现火灾隐患怎么办", "safety"),
        ("高处作业要注意什么", "safety"),
        ("我想学电工", "skill"),
        ("看不懂图纸怎么办", "skill"),
        ("钢筋绑扎有什么要求", "skill"),
        ("老板拖欠工资怎么办", "rights"),
        ("工伤了怎么维权", "rights"),
        ("没签合同有保障吗", "rights"),
        ("工地食堂几点开饭", "life"),
        ("想请假回趟家", "life"),
        ("最近干活好累啊", "companion"),
        ("想家了，孩子还在老家", "companion"),
        ("随便聊聊今天天气", "safety"),  # 无关键词兜底
    ],
)
def test_intent_classification(orch, text, expected):
    assert orch._classify_intent(text) == expected


def test_run_returns_expected_shape(orch):
    """集成测试：run() 返回结构完整且智能体路由正确。"""
    result = orch.run("test-intent-shape", "工资被拖欠怎么办")
    assert result["reply"]
    assert result["agent"] == "rights"
    assert result["intent"] == "rights"
    assert isinstance(result["references"], list)
    assert result["has_risk"] is False
