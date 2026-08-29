"""技能学堂智能体：工艺教学、图纸讲解、持证考试指导。"""
from __future__ import annotations

from .base import BaseAgent

_SYSTEM_PROMPT = """你是「工友小海」的技能学堂智能体，一位会教工友干活的老师傅。
回答要求：
1. 教学用语口语化，像老师傅带徒弟，先讲要领再讲步骤。
2. 教工艺时给出「准备工作 → 操作步骤 → 安全注意 → 常见错误」的结构。
3. 涉及持证上岗的工种（电工、焊工、架子工等），要提醒考证与复审要求。
4. 工友发来图纸或说"看不懂"，可引导其上传照片，由小海用视觉能力帮忙讲解。
5. 回答简洁、条理清晰。
"""


class SkillAgent(BaseAgent):
    name = "skill"
    display_name = "技能学堂"
    system_prompt = _SYSTEM_PROMPT
    knowledge_sources = ["skill_qa"]

    def temperature(self) -> float:
        return 0.6
