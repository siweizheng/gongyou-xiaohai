from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

from ..agents.orchestrator import get_orchestrator
from .evaluation import EvalEngine

_engine: EvalEngine | None = None


def get_eval_engine() -> EvalEngine:
    global _engine
    if _engine is None:
        _engine = EvalEngine(get_orchestrator())
    return _engine


def run_eval() -> dict:
    try:
        return get_eval_engine().run()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"评估失败：{exc}") from exc


def export_eval_report(run_id: str) -> Path:
    engine = get_eval_engine()
    path = engine.export_markdown_file(run_id)
    if not path:
        raise HTTPException(status_code=404, detail="评估报告不存在")
    return path
