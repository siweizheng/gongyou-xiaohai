"""评估 API 的下载与最新报告接口测试。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.evaluation import EvalEngine, EvalCase, EVAL_CASES  # noqa: E402
from app.agents.orchestrator import Orchestrator  # noqa: E402


def test_eval_engine_summary_keys():
    engine = EvalEngine(Orchestrator())
    result = engine.run("test-eval")
    assert "summary" in result
    assert "markdown" in result
    assert result["summary"]["total"] == len(EVAL_CASES)
    assert result["summary"]["score"] >= 0
    assert result["summary"]["grade"] in {"A", "B", "C", "D"}


def test_eval_markdown_contains_title():
    engine = EvalEngine(Orchestrator())
    result = engine.run("test-eval-md")
    md = result["markdown"]
    assert "# 工友小海 · 自动评分报告" in md
    assert "## 关键指标" in md


def test_eval_latest_store():
    engine = EvalEngine(Orchestrator())
    result = engine.run("test-eval-latest")
    latest = engine.get_latest()
    assert latest is not None
    assert latest["run_id"] == result["run_id"]


def test_highlights_present_or_empty():
    engine = EvalEngine(Orchestrator())
    result = engine.run("test-eval-highlights")
    assert isinstance(result["summary"]["highlights"], list)
