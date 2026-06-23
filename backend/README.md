# flyRag 知识库后端（最小闭环）

上传 txt → 本地向量化(bge-small-zh) → Chroma 向量库 → DeepSeek 问答。

## 技术栈
- FastAPI + Uvicorn
- 向量化：本地 `BAAI/bge-small-zh-v1.5`（DeepSeek 无 embedding 接口）
- 向量库：Chroma（本地持久化于 `data/chroma`）
- LLM：DeepSeek `deepseek-chat`（OpenAI 兼容接口）

## 启动步骤

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 下载本地 embedding 模型（约 95MB，走 hf-mirror 国内镜像）
python download_model.py

# 配置 DeepSeek Key（必填）
export DEEPSEEK_API_KEY=sk-你的key

# 启动
uvicorn main:app --reload --port 8000
```

> 说明：项目用 `truststore` 走系统证书解决 macOS Python 的 SSL 校验问题；
> embedding 模型通过 `download_model.py` 用 requests 直接从 hf-mirror 拉到
> `models/bge-small-zh-v1.5`，`config.py` 会自动优先加载该本地目录。

## 接口
- `POST /api/kb/upload`  上传 txt 入库（form-data，字段名 file）
- `GET  /api/kb/docs`    已入库文档列表
- `DELETE /api/kb/docs/{doc_id}`  删除文档
- `POST /api/chat`       问答，body: `{"messages":[{"role":"user","content":"..."}]}`

接口文档自动生成于 http://localhost:8000/docs
