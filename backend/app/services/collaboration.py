"""可解释的多智能体协同工作流。"""
from __future__ import annotations


def build_workflow(intent: str, has_image: bool = False, risk_level: str | None = None) -> list[dict]:
    steps = [
        {"key": "intent", "label": "识别用户意图", "detail": _intent_label(intent), "status": "done"},
        {"key": "agent", "label": "分发领域智能体", "detail": f"调用{_intent_label(intent)}智能体", "status": "done"},
    ]
    if has_image:
        steps.extend([
            {"key": "vision", "label": "分析现场图片", "detail": "多模态视觉模型提取风险线索", "status": "done"},
            {"key": "risk", "label": "评估风险等级", "detail": f"判定为{_risk_label(risk_level)}", "status": "done"},
            {"key": "evidence", "label": "检索安全规范", "detail": "关联安全规程知识库", "status": "done"},
            {"key": "handover", "label": "生成整改建议", "detail": "等待现场安全员复核", "status": "pending" if risk_level not in {"none", "low"} else "done"},
        ])
    elif intent in {"safety", "rights", "skill"}:
        steps.extend([
            {"key": "retrieve", "label": "检索领域知识", "detail": "匹配专业知识库内容", "status": "done"},
            {"key": "guardrail", "label": "执行回答纠偏", "detail": "检查风险边界与人工介入条件", "status": "done"},
        ])
    return steps


def _intent_label(intent: str) -> str:
    return {"safety": "安全守护", "skill": "技能学堂", "rights": "权益助手", "life": "生活管家", "companion": "知心陪伴"}.get(intent, "小海")


def _risk_label(level: str | None) -> str:
    return {"high": "高风险", "medium": "中风险", "low": "低风险", "none": "未发现明显风险"}.get(level or "none", "待评估")
