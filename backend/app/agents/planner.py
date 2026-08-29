"""Planner —— 任务规划器。

将用户请求（文本/图片）解析为按风险优先级排序的可执行任务序列，
并判定是否需要人工介入。产出结构化 plan 供 Executor 执行、前端展示。
"""
from __future__ import annotations

# 关键词 → 智能体路由表（按优先级排序）
_INTENT_RULES: list[tuple[str, str, list[str]]] = [
    ("companion", "companion", ["累", "想家", "难过", "孤独", "压力", "心烦", "无聊", "苦", "没意思", "辛苦", "想哭", "没劲", "撑不住", "聊聊天", "好累"]),
    ("rights", "rights", ["工资", "维权", "合同", "劳动法", "欠薪", "工伤", "社保", "仲裁",
                          "投诉", "劳动监察", "赔偿", "保险", "加班", "辞退"]),
    ("skill", "skill", ["电工", "焊工", "图纸", "工艺", "技能", "技术交底",
                        "操作", "方法", "怎么做", "怎么弄", "看不懂", "教学", "作业指导", "考证", "培训", "学习", "钢筋"]),
    ("life", "life", ["食堂", "住宿", "医疗", "班车", "请假", "报销", "购票", "快递", "后勤",
                      "生活", "开饭", "几点", "哪里", "宿舍", "药店"]),
    ("safety", "safety", ["安全", "隐患", "风险", "安全帽", "高坠", "防护", "应急", "事故", "灭火",
                          "火灾", "用电", "动火", "脚手架", "临边", "洞口", "违章", "坍塌", "吊装", "消防"]),
]

FALLBACK_AGENT = "safety"

# 智能体优先级（多任务编排时先处理谁）
_AGENT_PRIORITY = {"safety": 1, "rights": 2, "skill": 3, "life": 4, "companion": 5}

# 风险型意图（需要高优先级与人工介入评估）
_HIGH_PRIORITY_AGENTS = {"safety", "rights"}

# 各智能体的任务描述（用于任务编排清单展示）
_TASK_TEMPLATE = {
    "safety": "评估现场安全风险，输出防护与应急指引",
    "skill": "讲解施工工艺与技能要点",
    "rights": "梳理权益问题与维权路径",
    "life": "解答后勤生活问题",
    "companion": "陪伴倾听并疏导情绪",
}

_AGENT_LABEL = {
    "safety": "安全守护",
    "skill": "技能学堂",
    "rights": "权益助手",
    "life": "生活管家",
    "companion": "知心陪伴",
}


class TaskPlanner:
    """把一次用户请求变成可执行的任务序列。"""

    def __init__(self, agents: dict | None = None):
        # agents 仅用于取展示名；不传也不影响规划
        self.agents = agents or {}

    # -- 对外入口 -------------------------------------------------------
    def plan(self, user_input: str, has_image: bool = False) -> dict:
        """生成任务规划。

        返回 {summary, tasks, needs_human_review}。
        tasks: [{task_id, agent, label, action, priority, task_desc, status}]
        """
        if has_image:
            tasks = [self._make_task("safety", "inspect", "high")]
            summary = "检测到现场图片，编排「现场隐患识别」任务"
        else:
            intents = self.classify_intents(user_input)
            tasks = [
                self._make_task(
                    intent,
                    "answer",
                    "high" if intent in _HIGH_PRIORITY_AGENTS else "medium",
                )
                for intent in intents
            ]
            if len(tasks) == 1:
                label = _AGENT_LABEL.get(tasks[0]["agent"], "小海")
                summary = f"已规划 1 个子任务：交由{label}处理"
            else:
                main_label = _AGENT_LABEL.get(tasks[0]["agent"], "小海")
                summary = (
                    f"检测到 {len(tasks)} 个子任务，已按风险优先级编排，"
                    f"先处理{main_label}相关问题"
                )

        needs_human_review = any(t["priority"] == "high" for t in tasks)
        return {
            "summary": summary,
            "tasks": tasks,
            "needs_human_review": needs_human_review,
        }

    # -- 意图识别 -------------------------------------------------------
    def classify_intents(self, text: str) -> list[str]:
        """识别文本命中的全部意图（可能多个，按智能体优先级排序）。"""
        hits: set[str] = set()
        text = text or ""
        for _intent_name, agent_name, keywords in _INTENT_RULES:
            if any(kw in text for kw in keywords):
                hits.add(agent_name)
        if not hits:
            return [FALLBACK_AGENT]
        return sorted(hits, key=lambda a: _AGENT_PRIORITY.get(a, 99))

    def classify_intent(self, text: str) -> str:
        """返回最高优先级意图（兼容旧接口）。"""
        return self.classify_intents(text)[0]

    # -- 内部工具 -------------------------------------------------------
    def _make_task(self, agent: str, action: str, priority: str) -> dict:
        return {
            "task_id": f"t{agent}_{action}",
            "agent": agent,
            "label": _AGENT_LABEL.get(agent, agent),
            "action": action,  # answer | inspect
            "priority": priority,  # high | medium
            "task_desc": (
                "识别现场图片中的安全隐患，输出风险等级与整改建议"
                if action == "inspect"
                else _TASK_TEMPLATE.get(agent, f"由{agent}智能体处理该问题")
            ),
            "status": "pending",
        }
