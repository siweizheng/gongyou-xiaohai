"""安全守护智能体（核心场景）。

- 文本：安全规程问答、班前提醒、应急指引
- 图像：工地照片隐患识别（Qwen-VL）→ 风险等级 + 整改建议
"""
from __future__ import annotations

import json
import re

from ..services.llm import chat, chat_with_image, image_to_data_uri
from ..config import MOCK_MODE
from .base import BaseAgent

_SYSTEM_PROMPT = """你是「工友小海」的安全守护智能体，一名扎根建筑工地的 AI 安全协管员。
你的服务对象是一线建筑工人（工友）。回答要求：
1. 用通俗易懂的大白话，像工地老安全员一样叮嘱工友，少用术语。
2. 涉及规程时，先讲「为什么」，再讲「怎么做」，最后提醒「不这样做会怎样」。
3. 态度亲切、负责，必要时给出应急处理步骤。
4. 回答尽量简短有力，方便语音播报。
"""

_IMAGE_PROMPT = """你是建筑工地安全巡检 AI。请仔细分析这张工地现场照片，识别存在的安全隐患。
严格按照以下 JSON 格式输出（不要输出任何其他内容）：
{"has_risk": true或false, "risk_level": "high"|"medium"|"low"|"none", "risk_items": [{"type": "隐患类型，如未戴安全帽/临边防护缺失/高处作业未系安全带等", "location": "隐患所在位置", "desc": "简要描述", "suggestion": "具体整改建议"}], "analysis": "一两句话总结现场安全状况"}
如果没有明显隐患，has_risk 为 false，risk_level 为 "none"，risk_items 为空数组，analysis 给出鼓励性总结。"""


class SafetyAgent(BaseAgent):
    name = "safety"
    display_name = "安全守护"
    system_prompt = _SYSTEM_PROMPT
    knowledge_sources = ["safety_rules"]

    def temperature(self) -> float:
        return 0.4

    # -- 隐患识别（图像） ------------------------------------------------
    def handle_with_image(self, session_id: str, user_input: str, image_path: str) -> dict:
        # 先写入用户消息与画像
        self.store.add(session_id, "user", user_input or "（发送了一张现场照片）")
        self.store.extract_profile(session_id, user_input or "")

        if MOCK_MODE:
            # Mock 模式：返回示例隐患报告，保证离线也能走通闭环
            result = self._mock_image_report()
        else:
            image_uri = image_to_data_uri(image_path)
            # 图文联合：将用户描述与图片一起发送给视觉模型
            user_desc = user_input or "请仔细分析这张工地现场照片，识别所有安全隐患。"
            messages = [
                {"role": "user", "content": [
                    {"type": "text", "text": f"{_IMAGE_PROMPT}\n\n用户补充描述：{user_desc}"},
                    {"type": "image_url", "image_url": {"url": image_uri}},
                ]},
            ]
            raw = chat_with_image(messages, max_tokens=2000)
            result = self._parse_risk_json(raw)

        result["references"] = [
            "安全规程知识库 · 安全帽/高处作业/临边防护/临时用电/动火作业",
            "现场安全员复核优先",
        ]
        result["safety_notice"] = "AI 识别仅作辅助判断，现场安全员复核和项目管理规定优先。"
        result["reply"] = self._compose_risk_reply(result)

        # 再写入 AI 回复
        self.store.add(session_id, "assistant", result["reply"])

        # 补充 agent/intent 字段（与 orchestrator 返回格式一致）
        result["agent"] = self.name
        result["intent"] = self.name

        return result

    def _mock_image_report(self) -> dict:
        """Mock 模式下返回示例隐患报告，保证离线也能走通闭环。"""
        return {
            "has_risk": True,
            "risk_level": "medium",
            "risk_items": [
                {
                    "type": "高处作业未系安全带",
                    "location": "脚手架作业层",
                    "desc": "作业人员未系挂安全带，高坠风险极大",
                    "suggestion": "立即停止作业并系挂安全带，高挂低用；检查挂点是否牢固",
                },
                {
                    "type": "临边防护缺失",
                    "location": "楼面边缘",
                    "desc": "临边未设置防护栏杆，存在人员坠落风险",
                    "suggestion": "补装防护栏杆并挂设安全网，设置警示标识",
                },
                {
                    "type": "材料堆放堵塞通道",
                    "location": "作业面通道",
                    "desc": "材料堆放在安全通道上，影响疏散",
                    "suggestion": "立即清理通道，材料分类堆放至指定区域",
                },
            ],
            "analysis": "【演示模式 · 示例报告】现场发现 3 处安全隐患，总体判定为中风险。请立即通知现场安全员处理，必要时先停工整改。",
        }

    def _parse_risk_json(self, raw: str) -> dict:
        """解析模型输出的 JSON（兼容模型偶尔多输出文本的情况）。"""
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            return {"has_risk": False, "risk_level": "none", "risk_items": [], "analysis": raw}
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            return {"has_risk": False, "risk_level": "none", "risk_items": [], "analysis": raw}
        has_risk = bool(data.get("has_risk", False))
        level = str(data.get("risk_level", "none"))
        if level not in ("high", "medium", "low", "none"):
            level = "medium" if has_risk else "none"
        items = data.get("risk_items", []) or []
        analysis = data.get("analysis", "")
        return {
            "has_risk": has_risk,
            "risk_level": level,
            "risk_items": items,
            "analysis": analysis,
        }

    def _compose_risk_reply(self, result: dict) -> str:
        if not result["has_risk"]:
            return "小海替你看了看这张照片，现场整体状况不错，没发现明显隐患。" + (
                result["analysis"] or "继续保持，安全施工离不开每个人的警惕！"
            )
        level_label = {"high": "高风险", "medium": "中风险", "low": "低风险"}.get(
            result["risk_level"], "风险"
        )
        lines = [f"⚠️ 小海在这张照片里发现了 {len(result['risk_items'])} 处隐患，总体判定为【{level_label}】。"]
        for i, item in enumerate(result["risk_items"], 1):
            loc = f"（{item.get('location', '画面中')}）" if item.get("location") else ""
            desc = item.get("desc", item.get("type", ""))
            sug = item.get("suggestion", "")
            lines.append(f"{i}. {item.get('type', '隐患')}{loc}：{desc}")
            if sug:
                lines.append(f"   建议：{sug}")
        lines.append("请立即通知现场安全员处理，必要时先停工避险！")
        return "\n".join(lines)
