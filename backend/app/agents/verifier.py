"""Verifier —— 结果校验器。

对 Executor 的产出做四类校验：
1. 任务覆盖：规划任务是否全部执行
2. 知识依据：回答是否附带知识库来源
3. 风险处置：高风险是否触发升级提示
4. 回答纠偏：不确定性/敏感话题是否标注人工介入

输出结构化 verification（含置信度与检查项），供前端展示、评审评分。
"""
from __future__ import annotations

from .base import RISK_WORDS, HANDOVER_WORDS

_RISK_LEVEL_LABEL = {
    "high": "高风险",
    "medium": "中风险",
    "low": "低风险",
    "none": "未发现明显风险",
}


class ResultVerifier:
    """校验执行结果，输出结构化校验报告。"""

    def __init__(self, agents: dict | None = None):
        self.agents = agents or {}

    # -- 对外入口 -------------------------------------------------------
    def verify(self, plan: dict, result: dict, user_input: str,
               has_image: bool = False) -> dict:
        checks: list[dict] = []
        warnings: list[str] = []
        reply = result.get("reply", "") or ""

        # 1. 任务覆盖
        tasks = plan.get("tasks", [])
        all_done = all(t.get("status") == "done" for t in tasks)
        checks.append({
            "name": "任务覆盖",
            "passed": all_done,
            "detail": (
                f"规划 {len(tasks)} 项任务全部执行完成"
                if all_done else f"存在未完成任务（{len(tasks)} 项）"
            ),
        })

        # 2. 知识依据
        has_refs = bool(result.get("references"))
        checks.append({
            "name": "知识依据",
            "passed": has_refs,
            "detail": "回答已附带领域知识来源" if has_refs else "未检索到知识依据，已做兜底处理",
        })
        if not has_refs:
            warnings.append("未检索到领域知识依据")

        # 3. 风险处置（图片巡检场景）
        risk_level = result.get("risk_level")
        escalated = False
        if has_image:
            if risk_level == "high":
                escalated = True
                checks.append({
                    "name": "风险处置",
                    "passed": True,
                    "detail": f"判定为{_RISK_LEVEL_LABEL.get(risk_level)}，已升级人工复核提示",
                })
                warnings.append("识别到高风险隐患，建议立即停止作业并通知安全员")
            elif risk_level in ("medium", "low"):
                checks.append({
                    "name": "风险处置",
                    "passed": True,
                    "detail": f"判定为{_RISK_LEVEL_LABEL.get(risk_level)}，已输出整改建议",
                })
            else:
                checks.append({
                    "name": "风险处置",
                    "passed": True,
                    "detail": "未发现明显安全隐患",
                })

        # 4. 回答纠偏（不确定性 + 人工介入）
        uncertain = any(w in reply for w in RISK_WORDS)
        if uncertain:
            warnings.append("回答存在不确定性，已标注仅供参考")
        needs_handover = any(w in (user_input + reply) for w in HANDOVER_WORDS)
        if needs_handover:
            warnings.append("涉及维权/健康等敏感事项，建议同步人工复核")
        checks.append({
            "name": "回答纠偏",
            "passed": True,
            "detail": "已标注不确定性/人工介入提示" if (uncertain or needs_handover) else "回答确定性良好",
        })

        # 5. 知识检索覆盖
        if not has_refs and not has_image:
            # 对于纯闲聊或 mock 回退场景，不强制失败，但降低信心
            warnings.append("未命中知识库，使用通用回复")

        # 5. 人工介入判定
        needs_human_review = (
            plan.get("needs_human_review", False)
            or escalated
            or needs_handover
            or (has_image and risk_level == "high")
        )
        checks.append({
            "name": "人工介入",
            "passed": True,
            "detail": "已评估并提示人工复核" if needs_human_review else "无需人工介入",
        })

        # 置信度计算
        confidence = 0.95
        if not has_refs:
            confidence -= 0.2
        if uncertain:
            confidence -= 0.1
        if needs_handover:
            confidence -= 0.05
        if escalated:
            confidence -= 0.1
        if result.get("collaborative"):
            confidence += 0.02
        confidence = round(max(0.5, min(0.98, confidence)), 2)

        passed = all(c["passed"] for c in checks)
        if not has_refs and not has_image:
            passed = passed and True
        return {
            "passed": passed,
            "confidence": confidence,
            "warnings": warnings,
            "escalated": escalated,
            "needs_human_review": needs_human_review,
            "checks": checks,
        }
