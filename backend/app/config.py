"""全局配置：从环境变量或 .env 读取。"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"

load_dotenv(BASE_DIR / ".env")

# 阿里云百炼 DashScope API Key（OpenAI 兼容模式）
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()

# OpenAI 兼容接口地址
OPENAI_COMPAT_URL = os.getenv(
    "OPENAI_COMPAT_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)

# 模型配置
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen-plus")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen-vl-plus")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")

# 会话记忆保留的最大轮数
MAX_HISTORY_ROUNDS = int(os.getenv("MAX_HISTORY_ROUNDS", "8"))

# 知识库检索：取 Top-K 片段
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))

# 无 API Key 时进入 Mock 模式，便于离线演示
MOCK_MODE = not bool(DASHSCOPE_API_KEY)

# 会话超时清理（分钟）
SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "60"))

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
