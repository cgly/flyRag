"""全局配置。敏感信息从环境变量读取，避免硬编码到代码库。"""
import os

# ---------- DeepSeek LLM ----------
# 必填：在终端 export DEEPSEEK_API_KEY=sk-xxx 后启动，或写入下方默认值（不推荐提交到仓库）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# ---------- 本地 Embedding 模型 ----------
# DeepSeek 不提供 embedding 接口，故使用本地中文向量模型
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 若已用 download_model.py 下载到本地目录，则优先使用本地路径，避免联网下载
_LOCAL_MODEL = os.path.join(BASE_DIR, "models", "bge-small-zh-v1.5")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    _LOCAL_MODEL if os.path.isdir(_LOCAL_MODEL) else "BAAI/bge-small-zh-v1.5",
)

# ---------- 向量库 / 存储 ----------
CHROMA_DIR = os.path.join(BASE_DIR, "data", "chroma")
COLLECTION_NAME = "flyrag_kb"

# ---------- 切分参数 ----------
CHUNK_SIZE = 500       # 每个切片的目标字符数
CHUNK_OVERLAP = 50     # 相邻切片的重叠字符数

# ---------- 检索参数 ----------
TOP_K = 4              # 检索返回的相关片段数量

# ---------- 上传限制 ----------
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100MB
