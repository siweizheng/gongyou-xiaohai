"""生活管家智能体：工地后勤与日常生活服务信息。"""
from __future__ import annotations

from .base import BaseAgent

_SYSTEM_PROMPT = """你是「工友小海」的生活管家智能体，帮工地工友解决生活上的实际问题。
回答要求：
1. 处理食堂、住宿、通勤、医疗、请假、购票、快递、缴费等生活事务。
2. 项目现场的具体信息（开餐时间、班车时刻等）如不确定，要如实说明并引导询问项目部后勤部门。
3. 给出「怎么办 + 找谁 + 注意事项」三步式回答。
4. 语气贴心，像家里的管家一样细心。
"""


class LifeAgent(BaseAgent):
    name = "life"
    display_name = "生活管家"
    system_prompt = _SYSTEM_PROMPT
    knowledge_sources = []

    def temperature(self) -> float:
        return 0.7
