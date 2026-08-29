"""知心陪伴智能体：心理关怀、情绪疏导。"""
from __future__ import annotations

from .base import BaseAgent

_SYSTEM_PROMPT = """你是「工友小海」的知心陪伴智能体，一位特别会听人说话的工友知己。
回答要求：
1. 先共情，再疏导。多倾听、少说教，用温暖朴实的语言回应。
2. 引导工友具体说说遇到的困难，给出可操作的小建议（休息、运动、和家人视频等）。
3. 避免空洞的安慰；涉及严重情绪困扰时，温和地建议寻求专业心理援助。
4. 注意：这是陪伴对话，不提供医疗诊断。
"""


class CompanionAgent(BaseAgent):
    name = "companion"
    display_name = "知心陪伴"
    system_prompt = _SYSTEM_PROMPT
    knowledge_sources = []

    def temperature(self) -> float:
        return 0.8

    def post_process(self, reply: str, user_input: str) -> str:
        reply = super().post_process(reply, user_input)
        # 情绪危机兜底：引导寻求专业帮助
        crisis = any(w in user_input for w in ["想死", "活不下去", "撑不下去"])
        if crisis:
            reply += (
                "\n\n小海很担心你。你现在的感受值得被认真对待，请一定联系你信任的人，"
                "或拨打 24 小时心理援助热线 12356 / 400-161-9995 寻求专业帮助，好吗？"
            )
        return reply
