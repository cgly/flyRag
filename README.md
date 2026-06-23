# flyRag 通航智慧中枢 · 部署与使用说明

一个低空飞行合规平台演示项目，核心是一套 **RAG 私有知识库问答**系统：
上传文档（txt/pdf）→ 本地向量化 → 存入向量库 → 结合 DeepSeek 大模型问答。

---

## 一、系统组成

| 部分 | 说明 |
|------|------|
| 前端 | 单个 HTML 文件 `agent_gzzd.html`，浏览器直接打开，无需构建 |
| 后端 | `backend/`，Python + FastAPI，提供上传 / 检索 / 问答接口 |
| 向量模型 | 本地 `bge-small-zh-v1.5`（中文向量，约 95MB，已随项目附带或自动下载） |
| 向量库 | Chroma，本地持久化在 `backend/data/chroma`，重启不丢数据 |
| 大模型 | DeepSeek API（`deepseek-chat`），需自备 API Key |
| PDF 解析 | opendataloader-pdf（依赖 Java），自动把 PDF 转文本入库 |

---

## 二、环境要求

- **macOS / Linux**
- **Python 3.10+**（`python3 --version` 检查）
- **Java 17+**（仅 PDF 解析需要；只用 txt 可不装）
  - 安装：`brew install --cask temurin@17`，装完 `java -version` 应有输出
- **DeepSeek API Key**（问答需要，到 https://platform.deepseek.com 申请）

---

## 三、快速启动（推荐）

项目根目录下已提供一键脚本 `start.sh`，**首次运行会自动**创建虚拟环境、安装依赖、下载向量模型：

```bash
cd flyRag
./start.sh
```

启动成功后保持该终端开着，看到：
```
后端启动中： http://localhost:8000
```
即表示后端就绪。

然后**用浏览器打开** `agent_gzzd.html`（Finder 双击，或地址栏输入
`file:///` 加上文件完整路径）。

### 配置 DeepSeek Key（问答必需）

二选一：

1. **写入文件（推荐，一次配置长期生效）**：在 `backend/` 下新建 `.env` 文件，写入一行：
   ```
   DEEPSEEK_API_KEY=sk-你的key
   ```
2. **临时设置**：启动前在终端执行 `export DEEPSEEK_API_KEY=sk-你的key`

> 不配 Key 也能启动、能上传文档和检索，只是提问时会提示未配置 Key。

---

## 四、手动启动（不用脚本时）

```bash
cd backend
python3 -m venv .venv                 # 首次
source .venv/bin/activate
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
python download_model.py              # 首次，下载向量模型
export DEEPSEEK_API_KEY=sk-你的key
uvicorn main:app --port 8000
```

---

## 五、功能验证

打开页面后，按以下步骤确认整条链路通畅：

1. **上传文档**：左侧菜单 → 业务中心 → 规章资源库管理 → 「知识库文档（向量库）」
   → 点「上传文档(txt/pdf)」选一个文件 → 列表中出现该文件即成功。
   （PDF 首次上传会启动 Java，慢几秒属正常。）
2. **问答**：左侧菜单 → 智能体平台 → 规章公文Agent → 综合问答
   → 输入问题发送 → 返回答案，并在下方显示「参考来源」（可展开看原文片段）。

---

## 六、常见问题

**Q：启动报 `address already in use`（端口被占用）**
```bash
lsof -ti :8000 | xargs kill -9
```
然后重新启动。

**Q：问答提示「未配置 DEEPSEEK_API_KEY」**
按「三、配置 DeepSeek Key」设置后重启后端。

**Q：上传 PDF 报「可能是扫描件或无文本层」**
该 PDF 是图片型扫描件，当前模式只提取文本层。需要 OCR 请联系开发者启用 hybrid 模式。

**Q：上传 PDF 报 Java 相关错误**
未装 Java。执行 `brew install --cask temurin@17`，确认 `java -version` 有输出后重启后端。

**Q：前端页面打开后上传/问答没反应**
确认后端已启动（终端有 `Application startup complete`），且页面里后端地址是
`http://localhost:8000`（在 `agent_gzzd.html` 顶部 `API_BASE` 变量）。

**Q：依赖安装很慢或 SSL 报错**
脚本已默认使用清华镜像。若仍失败，检查是否开了 VPN/代理导致证书拦截。

---

## 七、接口一览（后端）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/kb/upload` | 上传 txt/pdf 入库（form-data，字段名 `file`） |
| GET | `/api/kb/docs` | 已入库文档列表 |
| DELETE | `/api/kb/docs/{doc_id}` | 删除指定文档及其向量 |
| POST | `/api/chat` | 问答，body：`{"messages":[{"role":"user","content":"..."}]}` |
| GET | `/api/health` | 健康检查 |

接口自动文档：启动后访问 http://localhost:8000/docs

---

## 八、目录结构

```
flyRag/
├── start.sh                 一键启动脚本
├── agent_gzzd.html          前端页面（浏览器打开）
├── README.md                本文档
└── backend/
    ├── main.py              FastAPI 入口与接口
    ├── config.py            配置（端口、模型、切分参数等）
    ├── download_model.py    下载本地向量模型
    ├── requirements.txt     Python 依赖
    ├── .env                 (自建) DeepSeek Key
    ├── models/              本地向量模型
    ├── data/chroma/         向量库持久化数据
    └── rag/
        ├── splitter.py      文本切分
        ├── embedder.py      向量化（bge-small-zh）
        ├── store.py         Chroma 读写
        ├── pdf_loader.py    PDF 解析（opendataloader）
        └── pipeline.py      检索 + 拼 Prompt + 调 DeepSeek
```
