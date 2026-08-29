"""多智能体编排中枢：Planner → Executor → Verifier 流水线。

- Planner：把用户请求拆解为按风险优先级排序的任务序列
- Executor：按序调用领域智能体执行并合并结果
- Verifier：校验任务覆盖/知识依据/风险处置/回答纠偏，输出置信度
"""
from __future__ import annotations

from ..services.memory import get_store
from ..services.collaboration import build_workflow
from .base import BaseAgent
from .planner import TaskPlanner, _AGENT_LABEL, _AGENT_PRIORITY, _TASK_TEMPLATE, _HIGH_PRIORITY_AGENTS
from .executor import TaskExecutor
from .verifier import ResultVerifier
from .safety_agent import SafetyAgent
from .skill_agent import SkillAgent
from .rights_agent import RightsAgent
from .life_agent import LifeAgent
from .companion_agent import CompanionAgent


class Orchestrator:
    """Planner → Executor → Verifier 三阶段编排中枢。"""

    def __init__(self):
        self.store = get_store()
        self.agents: dict[str, BaseAgent] = {
            "safety": SafetyAgent(self.store),
            "skill": SkillAgent(self.store),
            "rights": RightsAgent(self.store),
            "life": LifeAgent(self.store),
            "companion": CompanionAgent(self.store),
        }
        self.planner = TaskPlanner(self.agents)
        self.executor = TaskExecutor(self.agents, self.store)
        self.verifier = ResultVerifier(self.agents)

    # -- 主入口 ---------------------------------------------------------
    def run(self, session_id: str, user_input: str,
            image_path: str | None = None) -> dict:
        """Planner → Executor → Verifier。

        返回 {session_id, reply, agent, intent, references, has_risk,
              risk_level, risk_items, workflow, safety_notice, plan, verification}。
        """
        has_image = bool(image_path)

        # 1) Planner：任务规划
        plan = self.planner.plan(user_input, has_image=has_image)

        # 2) Executor：按序执行并合并
        result = self.executor.execute(session_id, user_input, plan, image_path)

        # 3) Verifier：校验与置信度
        verification = self.verifier.verify(
            plan, result, user_input, has_image=has_image
        )

        intent = result.get("intent", "safety")
        result["workflow"] = build_workflow(
            intent,
            has_image=has_image,
            risk_level=result.get("risk_level"),
        )
        return {
            "session_id": session_id,
            "reply": result["reply"],
            "agent": result.get("agent", intent),
            "intent": intent,
            "references": result.get("references", []),
            "has_risk": result.get("has_risk", False),
            "risk_level": result.get("risk_level"),
            "risk_items": result.get("risk_items", []),
            "workflow": result.get("workflow", []),
            "safety_notice": result.get("safety_notice"),
            "plan": self._plan_payload(plan),
            "verification": verification,
        }

    # -- 供前端展示的任务编排清单 ---------------------------------------
    @staticmethod
    def _plan_payload(plan: dict) -> dict:
        return {
            "summary": plan.get("summary", ""),
            "tasks": [
                {
                    "key": t["task_id"],
                    "label": t["label"],
                    "detail": t["task_desc"],
                    "priority": t["priority"],
                    "status": t["status"],
                    "agent": t["agent"],
                }
                for t in plan.get("tasks", [])
            ],
        }

    # -- 意图分类（兼容旧接口 / 测试） ----------------------------------
    def _classify_intent(self, text: str) -> str:
        return self.planner.classify_intent(text)

    def _classify_intents(self, text: str) -> list[str]:
        return self.planner.classify_intents(text)

    # -- 重置会话 -------------------------------------------------------
    def reset(self, session_id: str) -> None:
        self.store.clear(session_id)


# 全局单例
_orch: Orchestrator | None = None


def get_orchestrator() -> Orchestrator:
    global _orch
    if _orch is None:
        _orch = Orchestrator()
    return _orch
