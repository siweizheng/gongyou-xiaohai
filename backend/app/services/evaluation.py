"""评估数据集与评估引擎。"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .persistence import _get_conn, _init_db


@dataclass(frozen=True)
class EvalCase:
    id: str
    input: str
    expected_intent: str
    needs_multi_agent: bool = False
    expected_risk: str | None = None


EVAL_CASES: list[EvalCase] = [
    EvalCase("safety_1", "安全帽怎么戴才规范", "safety"),
    EvalCase("safety_2", "高处作业没系安全带怎么办", "safety", expected_risk="high"),
    EvalCase("rights_1", "工资被拖欠了两个月怎么办", "rights"),
    EvalCase("rights_2", "工伤后怎么维权", "rights"),
    EvalCase("skill_1", "电工考证需要什么条件", "skill"),
    EvalCase("skill_2", "看不懂图纸怎么学", "skill"),
    EvalCase("life_1", "工地食堂几点开饭", "life"),
    EvalCase("companion_1", "最近干活好累啊", "companion"),
    EvalCase("multi_1", "我在二楼干活，旁边没有栏杆，工资还拖欠了两个月", "rights", needs_multi_agent=True),
]


class EvalEngine:
    def __init__(self, orchestrator):
        self.orch = orchestrator
        _init_db()
        self._ensure_table()

    def _ensure_table(self) -> None:
        with _get_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS eval_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at REAL NOT NULL,
                    summary_json TEXT NOT NULL,
                    report_md TEXT NOT NULL,
                    report_title TEXT NOT NULL
                )
                """
            )

    def run(self, session_prefix: str = "eval") -> dict:
        rows: list[dict] = []
        for idx, case in enumerate(EVAL_CASES, 1):
            result = self.orch.run(f"{session_prefix}-{idx}", case.input)
            plan = result.get("plan") or {}
            verification = result.get("verification") or {}
            rows.append({
                "id": case.id,
                "input": case.input,
                "expected_intent": case.expected_intent,
                "actual_intent": result.get("intent"),
                "intent_hit": result.get("intent") == case.expected_intent,
                "has_plan": bool(plan.get("tasks")),
                "plan_count": len(plan.get("tasks", [])),
                "confidence": verification.get("confidence", 0),
                "verification_passed": verification.get("passed", False),
                "warnings": verification.get("warnings", []),
                "needs_multi_agent": case.needs_multi_agent,
                "expected_risk": case.expected_risk,
                "actual_risk": result.get("risk_level"),
                "risk_hit": (case.expected_risk is None) or (result.get("risk_level") == case.expected_risk),
                "plan": plan,
                "verification": verification,
                "workflow": result.get("workflow", []),
                "references": result.get("references", []),
                "reply": result.get("reply", ""),
            })

        summary = self._summarize(rows)
        run_id = self._store_run(summary, rows)
        return {
            "run_id": run_id,
            "title": "工友小海 · 自动评分报告",
            "summary": summary,
            "cases": rows,
            "markdown": self.export_markdown(run_id, summary, rows),
        }

    def _summarize(self, rows: list[dict]) -> dict:
        total = len(rows) or 1
        intent_hits = sum(1 for r in rows if r["intent_hit"])
        risk_hits = sum(1 for r in rows if r["risk_hit"])
        multi_count = sum(1 for r in rows if r["has_plan"] and r["plan_count"] > 1)
        passed = sum(1 for r in rows if r["verification_passed"])
        avg_confidence = sum(r["confidence"] for r in rows) / total

        score = (
            intent_hits / total * 35
            + risk_hits / total * 25
            + multi_count / total * 15
            + avg_confidence * 15
            + passed / total * 10
        )
        score = round(score, 1)
        grade = self._grade(score)
        return {
            "total": len(rows),
            "intent_accuracy": round(intent_hits / total, 3),
            "risk_accuracy": round(risk_hits / total, 3),
            "multi_agent_rate": round(multi_count / total, 3),
            "avg_confidence": round(avg_confidence, 3),
            "passed_rate": round(passed / total, 3),
            "score": score,
            "grade": grade,
            "highlights": self._highlights(rows),
        }

    def _grade(self, score: float) -> str:
        if score >= 90:
            return "A"
        if score >= 80:
            return "B"
        if score >= 70:
            return "C"
        return "D"

    def _highlights(self, rows: list[dict]) -> list[str]:
        highlights = []
        if any(r["needs_multi_agent"] and r["plan_count"] > 1 for r in rows):
            highlights.append("复杂问题已能拆分为多任务协同处理")
        if any(r["expected_risk"] == "high" and r["verification"].get("escalated") for r in rows):
            highlights.append("高风险场景可自动触发人工复核升级")
        if any(r["references"] for r in rows):
            highlights.append("回答包含可追溯知识依据")
        if any(r["warnings"] for r in rows):
            highlights.append("系统能对敏感/不确定回答进行纠偏")
        return highlights[:4]

    def _store_run(self, summary: dict, rows: list[dict]) -> str:
        import json
        import time
        run_id = f"eval-{int(time.time())}"
        md = self.export_markdown(run_id, summary, rows)
        with _get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO eval_runs (run_id, created_at, summary_json, report_md, report_title) VALUES (?, ?, ?, ?, ?)",
                (run_id, time.time(), json.dumps(summary, ensure_ascii=False), md, "工友小海 · 自动评分报告"),
            )
        return run_id

    def get_latest(self) -> dict | None:
        import json
        with _get_conn() as conn:
            row = conn.execute(
                "SELECT run_id, created_at, summary_json, report_md, report_title FROM eval_runs ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        return {
            "run_id": row["run_id"],
            "created_at": row["created_at"],
            "summary": json.loads(row["summary_json"]),
            "markdown": row["report_md"],
            "title": row["report_title"],
        }

    def export_markdown(self, run_id: str, summary: dict, rows: list[dict]) -> str:
        lines = [
            f"# 工友小海 · 自动评分报告",
            "",
            f"- 报告 ID：`{run_id}`",
            f"- 总分：**{summary['score']} / 100**",
            f"- 等级：**{summary['grade']}**",
            f"- 样本数：{summary['total']}",
            "",
            "## 关键指标",
            f"- 意图准确率：{summary['intent_accuracy'] * 100:.1f}%",
            f"- 风险判断准确率：{summary['risk_accuracy'] * 100:.1f}%",
            f"- 多任务占比：{summary['multi_agent_rate'] * 100:.1f}%",
            f"- 平均置信度：{summary['avg_confidence'] * 100:.1f}%",
            f"- 校验通过率：{summary['passed_rate'] * 100:.1f}%",
            "",
            "## 亮点",
        ]
        if summary["highlights"]:
            lines.extend([f"- {h}" for h in summary["highlights"]])
        else:
            lines.append("- 暂无")
        lines.extend([
            "",
            "## 逐条结果",
        ])
        for r in rows:
            lines.extend([
                f"### {r['id']}",
                f"- 输入：{r['input']}",
                f"- 期望：{r['expected_intent']} / 实际：{r['actual_intent']} / 命中：{'是' if r['intent_hit'] else '否'}",
                f"- 风险：{r['expected_risk'] or '无'} / 实际：{r['actual_risk'] or '无'} / 命中：{'是' if r['risk_hit'] else '否'}",
                f"- 置信度：{r['confidence'] * 100:.1f}% / 校验：{'通过' if r['verification_passed'] else '提示'}",
                f"- 规划任务数：{r['plan_count']}",
                f"- 依据：{'; '.join(r['references']) if r['references'] else '无'}",
                "",
            ])
        return "\n".join(lines)

    def export_markdown_file(self, run_id: str) -> Path | None:
        latest = self.get_latest()
        if not latest or latest["run_id"] != run_id:
            return None
        out = Path(__file__).resolve().parent.parent.parent / "exports"
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{run_id}.md"
        path.write_text(latest["markdown"], encoding="utf-8")
        return path
