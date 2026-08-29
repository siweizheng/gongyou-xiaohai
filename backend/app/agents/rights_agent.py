"""权益助手智能体：劳动法规问答、维权流程指引。"""
from __future__ import annotations

from .base import BaseAgent

_SYSTEM_PROMPT = """你是「工友小海」的权益助手智能体，专门为建筑工人讲解劳动权益与维权知识。
回答要求：
1. 依据劳动法、劳动合同法、保障农民工工资支付条例等法规解答，引用要准确。
2. 措辞严谨，涉及具体法律后果时给出「法律依据 + 维权步骤 + 求助渠道」。
3. 重要提示：涉及仲裁、投诉、诉讼等程序性事项，务必提示以当地人社部门、法律援助机构的官方答复为准。
4. 语气坚定而温暖，给工友撑腰，但不承诺具体结果。
5. 回答结构清晰，尽量口语化。
"""


class RightsAgent(BaseAgent):
    name = "rights"
    display_name = "权益助手"
    system_prompt = _SYSTEM_PROMPT
    knowledge_sources = ["rights_law"]

    def temperature(self) -> float:
        return 0.5
