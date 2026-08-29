"""智能体基类：统一对话入口、人设、知识库注入与纠偏机制。"""
from __future__ import annotations

import re

from ..services.llm import chat
from ..services.memory import SessionStore
from ..services.rag import get_knowledge_base

# 纠偏管理：答案可信度判定
RISK_WORDS = ["不确定", "无法确认", "建议咨询", "具体以", "仅供参考"]
# 敏感话题（维权/健康/法律）需要人工兜底的标记词
HANDOVER_WORDS = ["仲裁", "投诉", "监察", "诉讼", "120", "急救", "自杀"]


class BaseAgent:
    """领域智能体基类。

    - name: 智能体标识
    - system_prompt: 人设与行为约束
    - knowledge_sources: 允许注入的知识库来源
    """

    name = "base"
    display_name = "智能体"
    system_prompt = "你是一位友善的 AI 助手。"
    knowledge_sources: list[str] = []

    def __init__(self, store: SessionStore):
        self.store = store
        self.kb = get_knowledge_base()

    # -- 对外主入口 -----------------------------------------------------
    def handle(self, session_id: str, user_input: str, **kwargs) -> dict:
        """返回 dict：{reply, references, agent, intent}。
        
        注：本方法会自行写入用户消息与 AI 回复到会话记忆。
        """
        # 先写入用户消息与画像
        self.store.add(session_id, "user", user_input)
        self.store.extract_profile(session_id, user_input)

        result = self.respond(session_id, user_input, **kwargs)

        # 再写入 AI 回复
        self.store.add(session_id, "assistant", result["reply"])
        return result

    def respond(self, session_id: str, user_input: str, **kwargs) -> dict:
        """生成回复但不写会话记忆（供 Executor 多任务编排时避免重复写入）。"""
        context = self.build_context(session_id, user_input)
        messages = self.build_messages(session_id, context)
        reply = chat(messages, temperature=self.temperature())
        reply = self.post_process(reply, user_input)
        refs = [c["title"] for c in context.get("hits", [])]

        return {
            "reply": reply,
            "references": refs,
            "agent": self.name,
            "intent": self.name,
        }

    # -- 可覆写点 -------------------------------------------------------
    def temperature(self) -> float:
        return 0.7

    def build_context(self, session_id: str, user_input: str) -> dict:
        """默认注入知识库 Top-K 片段（按智能体允许的来源过滤）。"""
        hits = self.kb.search(user_input)
        if self.knowledge_sources:
            hits = [h for h in hits if h["source"] in self.knowledge_sources]
        return {"hits": hits, "kb_text": self.kb.format_context(hits)}

    def build_messages(self, session_id: str, context: dict) -> list[dict]:
        """构建 LLM 消息列表。
        
        注：用户消息已由 handle() 提前写入 store，此处直接从 history 读取即可，
        无需再次 append，避免重复。
        """
        profile = self.store.profile(session_id)
        prompt = self.system_prompt
        if profile.get("job"):
            prompt += f"\n（已知用户是{profile['job']}，回答尽量结合其岗位场景。）"
        if context["kb_text"]:
            prompt += (
                "\n\n【领域知识库（优先据此回答，注意区分来源）】\n" + context["kb_text"]
            )
        messages = [{"role": "system", "content": prompt}]
        messages.extend(self._history_messages(session_id))
        return messages

    def post_process(self, reply: str, user_input: str) -> str:
        """纠偏管理：识别不确定性，补充人工介入提示。"""
        reply = reply.strip()
        if not reply:
            reply = "抱歉，我刚刚没有听清你的问题，可以再描述一次吗？"
        uncertain = any(w in reply for w in RISK_WORDS)
        needs_handover = any(w in reply or w in user_input for w in HANDOVER_WORDS)
        if needs_handover:
            reply += "\n\n（涉及上述事项建议同步联系项目部安全员或属地有关部门，以官方答复为准。）"
        elif uncertain:
            reply += "\n\n以上信息仅供参考，具体情况以项目现场规定为准。"
        return reply

    # -- 工具方法 -------------------------------------------------------
    def _history_messages(self, session_id: str) -> list[dict]:
        msgs = self.store.history(session_id, as_list=True)
        return msgs

    def _last_user_input(self, session_id: str) -> str:
        msgs = self.store.history(session_id)
        if not msgs:
            return ""
        return msgs[-1]["content"]

    def _mask_words(self, text: str) -> str:
        return re.sub(r"(?<=.{2})[\u4e00-\u9fa5]{2}", "**", text)
