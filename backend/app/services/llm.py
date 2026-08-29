"""DashScope（OpenAI 兼容模式）大模型调用封装。

- 文本对话：chat()
- 视觉理解（隐患识别等）：chat_with_image()
- 向量化：embed()

无 API Key 或调用失败时自动降级到 Mock 回复，保证现场演示可用。
"""
from __future__ import annotations

import base64
import logging
import os
from pathlib import Path

import httpx

from ..config import (
    CHAT_MODEL,
    DASHSCOPE_API_KEY,
    EMBEDDING_MODEL,
    MOCK_MODE,
    OPENAI_COMPAT_URL,
    VISION_MODEL,
)

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(90.0, connect=15.0)


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }


# ---------------------------------------------------------------------------
# Mock 层：无 Key 时兜底，保证 Demo 不中断
# ---------------------------------------------------------------------------
_MOCK_RULES: list[tuple[str, str]] = [
    ("安全帽", "进入施工现场必须正确佩戴安全帽，系紧下颚带。帽衬与帽壳间距约 25~50mm，破损、老化的安全帽应立即更换，严禁戴不系下颚带的安全帽作业。"),
    ("高处作业", "高处作业必须系挂安全带，做到“高挂低用”，挂点应牢固可靠；2 米及以上临边、洞口作业必须设置防护栏杆或安全网，严禁抛物、严禁从高处往下抛掷物料。"),
    ("火灾", "动火作业必须办理动火审批手续，配备灭火器材并设专人监护；易燃易爆物品要分类存放、远离火源；发现火情立即切断电源、报警并组织疏散，严禁使用水扑救电气火灾。"),
    ("用电", "施工用电实行“一机一闸一漏一箱”，严禁私拉乱接电线；电缆不得拖地或泡水敷设，应架空或穿管保护；检修设备必须停电挂牌。"),
    ("工资", "工资应当按月足额支付，用人单位不得克扣或无故拖欠工资。若遇欠薪，可先与项目部协商，协商不成向当地劳动保障监察部门投诉举报，或申请劳动仲裁。"),
    ("工伤", "发生工伤后应及时就医并保留病历，同时向单位报告；单位应在 30 日内申请工伤认定，超期可由个人在 1 年内自行申请；认定后依法享受工伤保险待遇。"),
    ("合同", "入职应签订书面劳动合同，明确工作内容、工时、工资、保险等内容；没有书面合同的，可以保留工资条、考勤记录等作为劳动关系证据。"),
    ("电工", "电工属于特种作业，必须持证上岗，证书由应急管理部门考核颁发，每 3 年复审一次。想学电工可以参加职业技能培训，考试合格后取得相应证书。"),
    ("焊工", "焊工需取得特种作业操作证后方可上岗，作业时穿戴焊接防护用品，检查焊机及二次线绝缘，动火作业要办理审批并配灭火器。"),
    ("图纸", "看不懂图纸可以先用手机把图纸拍照，让小海帮你讲解：图纸上的符号、尺寸标注、施工做法，我会用通俗的话讲给你听。"),
    ("心理", "工友们长期离家在外，想家、孤独都是很正常的情感。你可以和我说说心里话，也可以多和家人视频联系，合理安排休息，压力大时可以拨打心理援助热线求助。"),
    ("食堂", "工地食堂和后勤服务信息，小海可以帮你查询。具体如开餐时间、生活服务地点等，可以问我，我会尽力为你解答。"),
]

MOCK_DEFAULT = "你好，我是工友小海！我可以帮你识别安全隐患、讲解安全规程、解答工资维权问题、陪你学习技能。你说说看，遇到什么情况啦？"


def _mock_reply(message: str) -> str:
    # 只取最新一条用户消息（避免历史累积导致匹配错位）
    last = message.split("\n")[-1] if "\n" in message else message
    for keyword, reply in _MOCK_RULES:
        if keyword in last:
            return reply
    return MOCK_DEFAULT


# ---------------------------------------------------------------------------
# 文本对话
# ---------------------------------------------------------------------------
def chat(
    messages: list[dict],
    model: str = CHAT_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 1500,
) -> str:
    if MOCK_MODE:
        user_messages = [m["content"] for m in messages if m["role"] == "user"]
        user_text = user_messages[-1] if user_messages else ""
        return _mock_reply(user_text)
    try:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{OPENAI_COMPAT_URL}/chat/completions",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # noqa: BLE001 现场网络异常时降级
        logger.warning("LLM 调用失败，降级到 Mock：%s", exc)
        user_text = "\n".join(m["content"] for m in messages if m["role"] == "user")
        return _mock_reply(user_text)


# ---------------------------------------------------------------------------
# 视觉理解
# ---------------------------------------------------------------------------
def chat_with_image(
    messages: list[dict],
    model: str = VISION_MODEL,
    max_tokens: int = 2000,
) -> str:
    if MOCK_MODE:
        return "【离线演示模式】未配置 DashScope API Key，暂时无法真实识别图片。配置 DASHSCOPE_API_KEY 后即可上传照片识别安全隐患。"
    try:
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{OPENAI_COMPAT_URL}/chat/completions",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # noqa: BLE001
        logger.warning("视觉模型调用失败，降级到 Mock：%s", exc)
        return "抱歉，图片识别服务暂时不可用。请检查网络或稍后再试，你也可以先用文字描述现场情况，我来帮你判断。" + _mock_reply("")


# ---------------------------------------------------------------------------
# 向量化
# ---------------------------------------------------------------------------
def embed(texts: list[str], model: str = EMBEDDING_MODEL) -> list[list[float]]:
    """返回 embeddings 列表。失败时返回空列表，由调用方走关键词兜底。"""
    if MOCK_MODE:
        return []
    try:
        payload = {"model": model, "input": texts}
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{OPENAI_COMPAT_URL}/embeddings",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()["data"]
            data.sort(key=lambda d: d["index"])
            return [d["embedding"] for d in data]
    except Exception as exc:  # noqa: BLE001
        logger.warning("Embedding 调用失败，走关键词兜底：%s", exc)
        return []


# ---------------------------------------------------------------------------
# 图片 → Base64 Data URI
# ---------------------------------------------------------------------------
def image_to_data_uri(image_path: str | Path) -> str:
    path = Path(image_path)
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def is_mock_mode() -> bool:
    return MOCK_MODE
