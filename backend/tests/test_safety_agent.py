"""安全智能体风险 JSON 解析测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.safety_agent import SafetyAgent  # noqa: E402
from app.services.memory import InMemorySessionStore  # noqa: E402


def make_agent():
    return SafetyAgent(InMemorySessionStore())


def test_parse_valid_json():
    raw = (
        '{"has_risk": true, "risk_level": "high", '
        '"risk_items": [{"type": "未戴安全帽", "location": "画面左侧", '
        '"desc": "工人未佩戴安全帽", "suggestion": "立即佩戴"}], '
        '"analysis": "存在一处高风险隐患"}'
    )
    result = make_agent()._parse_risk_json(raw)
    assert result["has_risk"] is True
    assert result["risk_level"] == "high"
    assert len(result["risk_items"]) == 1
    assert result["risk_items"][0]["type"] == "未戴安全帽"


def test_parse_json_with_extra_text():
    """模型输出包含多余文本时仍能提取 JSON。"""
    raw = '好的，分析如下：{"has_risk": false, "risk_level": "none", "risk_items": [], "analysis": "现场整洁"} 完毕。'
    result = make_agent()._parse_risk_json(raw)
    assert result["has_risk"] is False
    assert result["risk_level"] == "none"
    assert result["risk_items"] == []


def test_parse_invalid_json_returns_safe_default():
    raw = "抱歉，我无法识别这张图片。"
    result = make_agent()._parse_risk_json(raw)
    assert result["has_risk"] is False
    assert result["risk_level"] == "none"
    assert result["risk_items"] == []
    assert result["analysis"] == raw


def test_parse_invalid_risk_level_normalized():
    raw = '{"has_risk": true, "risk_level": "严重", "risk_items": [], "analysis": "x"}'
    result = make_agent()._parse_risk_json(raw)
    assert result["has_risk"] is True
    assert result["risk_level"] == "medium"  # 非法值归一化为 medium


def test_compose_risk_reply_contains_suggestion():
    result = {
        "has_risk": True,
        "risk_level": "medium",
        "risk_items": [
            {"type": "临边防护缺失", "location": "二层平台", "desc": "栏杆有缺口", "suggestion": "补装防护栏杆"}
        ],
        "analysis": "",
    }
    reply = make_agent()._compose_risk_reply(result)
    assert "中风险" in reply
    assert "补装防护栏杆" in reply
    assert "安全员" in reply


def test_compose_risk_reply_no_risk():
    result = {"has_risk": False, "risk_level": "none", "risk_items": [], "analysis": ""}
    reply = make_agent()._compose_risk_reply(result)
    assert "没发现明显隐患" in reply
