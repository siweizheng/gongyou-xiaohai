"""工友小海 —— FastAPI 后端入口。

接口：
- GET  /api/health        健康检查
- POST /api/chat          智能体对话（文本 + 可选图片 Base64）
- POST /api/upload        隐患识别（图片直传，返回结构化报告）
- POST /api/session/reset 重置会话
"""
from __future__ import annotations

import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .agents.orchestrator import get_orchestrator
from .config import MOCK_MODE, UPLOAD_DIR
from .schemas import (
    BriefingRequest,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    SafetyReport,
    TaskUpdate,
)
from .services.workflow import get_inspection_store
from .services.eval_api import run_eval, get_eval_engine, export_eval_report

app = FastAPI(
    title="工友小海 · AI 智能体",
    description="面向建筑一线工人的多智能体 AI 伙伴",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        mock_mode=MOCK_MODE,
        capabilities=["多智能体路由", "RAG知识库", "图文隐患识别", "整改闭环", "班前安全晨会"],
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    orch = get_orchestrator()
    image_path: str | None = None
    if req.image_base64:
        image_path = _save_base64_image(
            req.image_base64, req.image_format or "jpg", req.session_id
        )
    try:
        result = orch.run(req.session_id, req.message.strip(), image_path)
        if image_path:
            report = get_inspection_store().create(result)
            result["report_id"] = report["report_id"]
            result["status"] = report["status"]
        return ChatResponse(**result)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"智能体处理失败：{exc}") from exc


@app.post("/api/upload", response_model=SafetyReport)
async def upload_photo(file: UploadFile = File(...)) -> SafetyReport:
    """图片直传 → 结构化隐患识别报告。"""
    ext = Path(file.filename or "photo.jpg").suffix.lower()
    if ext not in _ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="仅支持 jpg/png/webp 图片")
    path = UPLOAD_DIR / f"photo_{int(time.time())}{ext}"
    path.write_bytes(await file.read())

    from .agents.safety_agent import SafetyAgent
    from .services.memory import get_store

    agent = SafetyAgent(get_store())
    result = agent.handle_with_image("upload", "", str(path))
    report = get_inspection_store().create(result)
    return SafetyReport(
        report_id=report["report_id"],
        has_risk=result["has_risk"],
        risk_level=result["risk_level"],
        risk_items=result["risk_items"],
        analysis=result.get("analysis", ""),
        references=result.get("references", []),
        workflow=[],
        status=report["status"],
    )


@app.post("/api/session/reset")
def reset_session(session_id: str) -> dict:
    get_orchestrator().reset(session_id)
    return {"ok": True, "session_id": session_id}


@app.post("/api/knowledge/reload")
def reload_knowledge() -> dict:
    """热加载知识库（无需重启服务）。"""
    from .services.rag import reload_knowledge_base
    kb = reload_knowledge_base()
    return {
        "ok": True,
        "chunks_loaded": len(kb._chunks),
        "embeddings_loaded": len(kb._embeddings),
    }


@app.get("/api/dashboard")
def dashboard(session_id: str = "default") -> dict:
    """安全驾驶舱数据。"""
    store = get_inspection_store()
    profile = get_orchestrator().store.profile(session_id)
    stats = store.stats()
    return {
        "safety_index": max(60, 96 - stats["pending_fixes"] * 7),
        "today_risks": stats["today_risks"],
        "pending_fixes": stats["pending_fixes"],
        "training_progress": profile.get("training_progress", 72),
        "job": profile.get("job", "钢筋工"),
        "focus": ["临边防护", "吊装作业"],
        "profile": profile,
    }


@app.get("/api/eval/run")
def eval_run() -> dict:
    """运行结构化评估集。"""
    return run_eval()


@app.get("/api/eval/latest")
def eval_latest() -> dict:
    latest = get_eval_engine().get_latest()
    if not latest:
        raise HTTPException(status_code=404, detail="暂无评估报告")
    return latest


@app.get("/api/eval/export")
def eval_export() -> FileResponse:
    latest = get_eval_engine().get_latest()
    if not latest:
        raise HTTPException(status_code=404, detail="暂无可导出的评估报告")
    path = export_eval_report(latest["run_id"])
    return FileResponse(path, filename=path.name, media_type="text/markdown; charset=utf-8")


@app.get("/api/inspection/{report_id}")
def get_inspection(report_id: str) -> dict:
    report = get_inspection_store().get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="巡检报告不存在")
    return report


@app.post("/api/inspection/{report_id}/status")
def update_inspection(report_id: str, update: TaskUpdate) -> dict:
    report = get_inspection_store().update(report_id, update.status)
    if not report:
        raise HTTPException(status_code=404, detail="巡检报告不存在")
    return report


@app.post("/api/briefing")
def generate_briefing(req: BriefingRequest) -> dict:
    """生成班前 3 分钟安全晨会内容。"""
    hazards = "、".join(req.hazards) if req.hazards else "现场临时风险"
    content = (
        f"今日班前提醒 · {req.job}\n\n"
        f"今天主要进行：{req.work_content}。天气：{req.weather}。\n\n"
        f"重点注意三件事：\n1. 作业前检查安全帽、安全带和工具；\n"
        f"2. 重点关注{hazards}，发现防护缺失先停工再报告；\n"
        "3. 吊物下方禁止站人，严禁擅自拆除防护设施。\n\n"
        "开工前请班组长确认安全交底，大家互相提醒，平安下班。"
    )
    return {
        "title": f"今日班前提醒 · {req.job}",
        "content": content,
        "checklist": ["安全帽系紧", "安全带高挂低用", "作业面防护已检查", "班前交底已确认"],
        "quiz": [
            {"question": "高处作业安全带应做到什么？", "answer": "高挂低用"},
            {"question": "吊装时吊物下方能不能站人？", "answer": "不能"},
            {"question": "发现防护缺失先做什么？", "answer": "停止作业并报告"},
        ],
    }


def _save_base64_image(data: str, fmt: str, session_id: str) -> str:
    import base64

    ext = f".{fmt}" if fmt in ("jpg", "jpeg", "png", "webp") else ".jpg"
    if ext == ".jpeg":
        ext = ".jpg"
    try:
        raw = base64.b64decode(data.split(",")[-1])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="图片 Base64 解码失败") from exc
    path = UPLOAD_DIR / f"{session_id}_{int(time.time() * 1000)}{ext}"
    path.write_bytes(raw)
    return str(path)
