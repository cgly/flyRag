#!/usr/bin/env bash
# flyRag 一键启动脚本（后端服务）
# 首次运行会自动创建虚拟环境、安装依赖、下载向量模型；之后直接启动。
# 用法：  ./start.sh
set -e

# 切到脚本所在目录的 backend 子目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/backend"

PORT="${PORT:-8000}"
# 国内镜像，绕开 SSL 拦截与下载慢的问题
PIP_MIRROR="https://pypi.tuna.tsinghua.edu.cn/simple"
PIP_HOST="pypi.tuna.tsinghua.edu.cn"

echo "============================================="
echo "  flyRag 知识库后端启动"
echo "============================================="

# ---------- 1. 检查 Python ----------
if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ 未找到 python3，请先安装 Python 3.10+"
  exit 1
fi

# ---------- 2. 检查 Java（PDF 解析需要） ----------
if ! command -v java >/dev/null 2>&1; then
  echo "⚠️  未检测到 Java，PDF 解析功能将不可用（txt 上传不受影响）。"
  echo "    如需解析 PDF，请安装 JDK 17：brew install --cask temurin@17"
else
  echo "✓ Java 已就绪：$(java -version 2>&1 | head -1)"
fi

# ---------- 3. 虚拟环境 ----------
if [ ! -d ".venv" ]; then
  echo "→ 首次运行，创建虚拟环境 .venv ..."
  python3 -m venv .venv
fi
source .venv/bin/activate

# ---------- 4. 依赖（用是否装了 fastapi 粗略判断） ----------
if ! python -c "import fastapi" >/dev/null 2>&1; then
  echo "→ 安装依赖（首次较慢）..."
  pip install -U pip -i "$PIP_MIRROR" --trusted-host "$PIP_HOST" -q
  pip install -r requirements.txt -i "$PIP_MIRROR" --trusted-host "$PIP_HOST"
else
  echo "✓ Python 依赖已安装"
fi

# ---------- 5. 向量模型 ----------
if [ ! -f "models/bge-small-zh-v1.5/model.safetensors" ]; then
  echo "→ 下载本地向量模型 bge-small-zh-v1.5（约 95MB）..."
  python download_model.py
else
  echo "✓ 向量模型已就绪"
fi

# ---------- 6. DeepSeek Key ----------
# 优先读取 backend/.env 文件（KEY=value 形式），其次用已有环境变量
if [ -f ".env" ]; then
  set -a; source .env; set +a
fi
if [ -z "$DEEPSEEK_API_KEY" ]; then
  echo "⚠️  未配置 DEEPSEEK_API_KEY，问答功能不可用（上传/检索不受影响）。"
  echo "    配置方法二选一："
  echo "      1) 在 backend/.env 写入一行： DEEPSEEK_API_KEY=sk-你的key"
  echo "      2) 启动前执行： export DEEPSEEK_API_KEY=sk-你的key"
else
  echo "✓ DeepSeek Key 已配置"
fi

# ---------- 7. 端口占用检查 ----------
if lsof -ti ":$PORT" >/dev/null 2>&1; then
  echo "⚠️  端口 $PORT 已被占用。如需释放： lsof -ti :$PORT | xargs kill -9"
  exit 1
fi

# ---------- 8. 启动 ----------
echo "---------------------------------------------"
echo "  后端启动中： http://localhost:$PORT"
echo "  接口文档：   http://localhost:$PORT/docs"
echo "  前端页面：   用浏览器打开 agent_gzzd.html"
echo "  按 Ctrl+C 停止服务"
echo "---------------------------------------------"
exec uvicorn main:app --port "$PORT"
