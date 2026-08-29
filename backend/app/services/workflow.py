"""现场巡检报告存储与闭环管理。"""
from __future__ import annotations

import threading
import time
import uuid


class InspectionStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._reports: dict[str, dict] = {}

    def create(self, data: dict) -> dict:
        with self._lock:
            report_id = f"R-{time.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            report = {
                "report_id": report_id,
                "created_at": time.time(),
                "updated_at": time.time(),
                "has_risk": bool(data.get("has_risk", False)),
                "risk_level": data.get("risk_level", "none"),
                "risk_items": data.get("risk_items", []),
                "analysis": data.get("reply") or data.get("analysis", ""),
                "references": data.get("references", []),
                "workflow": data.get("workflow", []),
                "status": "pending_review" if data.get("has_risk") else "clear",
            }
            self._reports[report_id] = report
            return report

    def get(self, report_id: str) -> dict | None:
        return self._reports.get(report_id)

    def update(self, report_id: str, status: str) -> dict | None:
        with self._lock:
            report = self._reports.get(report_id)
            if not report:
                return None
            report["status"] = status
            report["updated_at"] = time.time()
            self._reports[report_id] = report
            return report

    def stats(self) -> dict:
        with self._lock:
            today = time.strftime("%Y-%m-%d")
            today_risks = sum(1 for r in self._reports.values() if r["has_risk"])
            pending_fixes = sum(1 for r in self._reports.values() if r["status"] in {"pending_review", "pending_fix", "rechecking"})
            return {"today": today, "today_risks": today_risks, "pending_fixes": pending_fixes}


_store: InspectionStore | None = None


def get_inspection_store() -> InspectionStore:
    global _store
    if _store is None:
        _store = InspectionStore()
    return _store
