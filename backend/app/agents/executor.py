"""Executor —— 任务执行器。

按 Planner 产出的任务序列依次调用领域智能体，合并多智能体结果，
统一写入会话记忆，避免重复写历史。产出 result 供 Verifier 校验。
"""
from __future__ import annotations

from ..services.memory import SessionStore


class TaskExecutor:
    """按序执行规划任务并合并结果。"""

    def __init__(self, agents: dict, store: SessionStore):
        self.agents = agents
        self.store = store

    # -- 对外入口 -------------------------------------------------------
    def execute(self, session_id: str, user_input: str, plan: dict,
                image_path: str | None = None) -> dict:
        """执行任务序列，返回合并后的结果 dict。"""
        tasks = plan["tasks"]
        has_inspect = any(t["action"] == "inspect" for t in tasks)

        # 有图片巡检任务时，由 handle_with_image 自行写入用户消息与回复；
        # 纯文本路径由本执行器统一写一次用户消息，避免多智能体重复写入。
        if not has_inspect:
            self.store.add(session_id, "user", user_input)
            self.store.extract_profile(session_id, user_input)

        results: list[dict] = []
        for task in tasks:
            agent = self.agents[task["agent"]]
            if task["action"] == "inspect":
                result = agent.handle_with_image(session_id, user_input, image_path)
            else:
                # respond() 不写历史，由执行器统一写入
                result = agent.respond(session_id, user_input)
            result["_task"] = task
            task["status"] = "done"
            results.append(result)

        combined = self._combine(results)

        # 纯文本路径：写一次合并后的 AI 回复
        if not has_inspect:
            self.store.add(session_id, "assistant", combined["reply"])

        return combined

    # -- 结果合并 -------------------------------------------------------
    def _combine(self, results: list[dict]) -> dict:
        """合并多智能体结果：主智能体为第一项，其余作为协同补充。"""
        main = dict(results[0])
        main.pop("_task", None)
        main["collaborative"] = len(results) > 1

        if len(results) == 1:
            return main

        references: list[str] = []
        chunks = [main.get("reply", "")]
        for res in results[1:]:
            task = res.get("_task", {})
            label = task.get("label", res.get("intent", "小海"))
            if res.get("reply"):
                chunks.append(f"【{label}协同补充】\n{res['reply']}")
            references.extend(res.get("references", []))
        main["reply"] = "\n\n".join(chunks)
        main["references"] = list(dict.fromkeys(
            main.get("references", []) + references
        ))
        return main
