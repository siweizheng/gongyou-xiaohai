from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", description="会话 ID")
    message: str = Field("", description="用户文本消息")
    image_base64: Optional[str] = Field(None, description="Base64 编码的图片（可选）")
    image_format: Optional[Literal["jpg", "png", "jpeg", "webp"]] = Field(None)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    agent: str = "safety"
    intent: str = ""
    references: list[str] = Field(default_factory=list)
    has_risk: bool = False
    risk_level: Optional[str] = None
    risk_items: list[dict] = Field(default_factory=list)
    report_id: Optional[str] = None
    status: Optional[str] = None
    workflow: list[dict] = Field(default_factory=list)
    safety_notice: Optional[str] = None
    plan: Optional[dict] = Field(None, description="任务编排清单 {summary, tasks}")
    verification: Optional[dict] = Field(None, description="校验结果：passed/confidence/warnings/escalated/checks")


class SafetyReport(BaseModel):
    report_id: str = ""
    has_risk: bool
    risk_level: Literal["high", "medium", "low", "none"]
    risk_items: list[dict] = Field(default_factory=list)
    analysis: str = ""
    references: list[str] = Field(default_factory=list)
    workflow: list[dict] = Field(default_factory=list)
    status: Literal["clear", "pending_review", "pending_fix", "rechecking", "resolved"] = "pending_review"


class TaskUpdate(BaseModel):
    status: Literal["pending_fix", "reviewing", "resolved"]


class BriefingRequest(BaseModel):
    job: str = "钢筋工"
    work_content: str = "梁板钢筋绑扎"
    hazards: list[str] = Field(default_factory=lambda: ["临边防护", "吊装作业", "洞口防护"])
    weather: str = "晴，最高气温 31℃"


class HealthResponse(BaseModel):
    status: str = "ok"
    mock_mode: bool = False
    version: str = "1.1.0"
    capabilities: list[str] = Field(default_factory=list)
