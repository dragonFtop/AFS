# AFS · Agent For Students

> 面向个人学习者的 RAG + Agent 全流程学习助手：资料入库 → 检索问答 → 主动回忆出题 → 答题记录 → 学习报告 → 学习规划 → 笔记沉淀 → 前沿追踪，并支持每日邮件简报。

- **后端**：FastAPI + SQLAlchemy + SQLite + ChromaDB + APScheduler
- **前端**：React 18 + TypeScript + Vite + React Router（粉彩极光毛玻璃风）
- **模型**：OpenAI 兼容 LLM（默认 DeepSeek）+ 本地 Embedding（bge-small-zh-v1.5）

---

## 为什么做这个

### 我们面对的学习困境

在语言、框架、面试题、算法题的长期自学中，普遍存在四个问题：

1. **资料分散，学完就忘**。PDF、文档、笔记散落在各处，被动阅读后缺少主动回忆，知识留不下来；艾宾浩斯遗忘曲线提醒我们，没有间隔复习的输入几乎是无效投入。
2. **通用 AI 不了解"我"的学习背景**。直接向大模型提问，答案与自己上传过的资料、做过的错题完全脱节，既无法引用个人知识来源，也无法判断我到底掌握了多少。
3. **没有数据沉淀，不知道下一步学什么**。答题记录如果不被结构化保存，就无法识别薄弱点、无法量化掌握度，"今天该学什么"全凭感觉，学习计划难以坚持。
4. **工具不会主动来找我**。工作一忙就不会主动打开学习网站，复习提醒、学习反馈需要一种不依赖"我记得打开 App"的异步触达方式。

### AFS 如何解决

| 痛点 | AFS 的解法 |
| --- | --- |
| 学完就忘、缺少回忆 | 掌握度驱动的间隔重复引擎，自动排期每日待复习题，用选择题/判断题进行主动回忆 |
| AI 回答与个人资料脱节 | RAG 按需检索个人知识库，命中资料时给出引用来源与原文片段，通用回答明确标注以防幻觉 |
| 不知道薄弱点与下一步 | 答题数据全程落库，自动生成统计诊断报告与带分步执行说明的 7 天学习规划 |
| 不会主动打开工具 | APScheduler 定时聚合当天学习数据，通过每日邮件简报推送到手机，通勤路上即可查看 |

一句话概括：**AFS 把"资料管理 → 检索问答 → 主动回忆 → 数据诊断 → 行动规划 → 异步提醒"串成一个可持续运转的闭环，让自学从"凭感觉"变成"有数据、有反馈、有节奏"。**

---

## 功能展示

### 智能问答

基于知识库的 RAG 问答：自动判断问题是否需要检索，命中资料时标注引用来源与片段；通用问题直接作答并明确提示"不来自知识库"，避免知识幻觉。

![智能问答](docs/screenshots/chat.jpg)

### 知识库

按主题管理学习资料，支持 PDF / DOCX / TXT / Markdown 上传，自动解析、分块、向量化入库，资料状态实时可见。

![知识库](docs/screenshots/knowledge.jpg)

### 复习（主动回忆）

掌握度驱动的间隔重复：依据答题记录自动排期每日待复习题目，支持选择题 / 判断题，以"拷问式"主动回忆替代被动阅读。

![复习](docs/screenshots/review.jpg)

### 笔记

可从对话内容一键生成结构化笔记，沉淀学习过程中的关键结论，形成可回看的个人知识资产。

![笔记](docs/screenshots/notes.jpg)

### 学习报告

打开页面直接展示最近一次生成的历史报告（统计卡片、AI 诊断结论、正确率趋势、主题掌握度、薄弱点），无需等待；点击右上角主按钮才触发新一轮生成，并显示"上次生成"时间。

![学习报告](docs/screenshots/report.jpg)

### 学习规划

基于知识库覆盖度与薄弱点生成 7 天行动日历；每个任务附带编号步骤时间线，完整展示"怎么做 → 用什么资料 → 如何检验"的执行全流程。同样支持历史直出与手动重新生成。

![学习规划](docs/screenshots/plan.jpg)

### 前沿追踪

通过关键词 / RSS 源抓取行业资讯，LLM 自动生成一句话摘要与结合学习场景的创意建议，保持对技术前沿的敏感度。

![前沿追踪](docs/screenshots/sources.jpg)

### 每日邮件简报

APScheduler 在设定时间自动聚合复习提醒、今日习题、学习报告与学习规划，通过 SMTP 发送到个人邮箱。无需打开电脑或登录系统，手机上即可收到当天的学习反馈与行动建议，真正实现"服务主动找人"。

![手机收到每日简报](docs/screenshots/邮箱收到报告.jpg)

### 系统设置

可视化配置 LLM、Embedding、HuggingFace 镜像与 SMTP 邮件参数，以及每日简报时间、接收邮箱与简报板块，无需手动改配置文件。

![系统设置](docs/screenshots/settings.jpg)

---

## 核心特性

- **完整学习闭环**：资料 → 问答 → 出题 → 答题 → 报告 → 规划 → 笔记，数据全程落库可追溯
- **RAG 按需检索**：路由层先判断是否需要检索，兼顾知识库精准回答与通用问题体验
- **快照式报告/规划**：生成结果持久化到 SQLite，页面打开秒回历史内容，GET 请求永不触发 LLM
- **掌握度模型**：答题结果驱动掌握 / 学习 / 薄弱三态划分与间隔重复排期
- **异步每日简报**：APScheduler 定时聚合学习数据，经 SMTP 邮件推送，电脑关机也能收到
- **本地向量库**：ChromaDB + 本地中文 Embedding 模型，资料不出本机
- **统一视觉体系**：CSS 变量单一数据源的粉彩极光设计，毛玻璃卡片、大圆角、柔和动效

## 技术架构

```
┌─────────────────────────── 前端 (Vite 5173) ───────────────────────────┐
│  React 18 + TypeScript                                                  │
│  问答 / 知识库 / 复习 / 笔记 / 报告 / 规划 / 追踪 / 设置                 │
└──────────────────────────────────┬────────────────────────────────────┘
                            /api  (Vite proxy)
┌──────────────────────────────────▼────────────────────────────────────┐
│                        FastAPI 后端 (uvicorn 8000)                      │
│  routers ─ services（chat / rag / quiz / report / plan / hotspot…）     │
│         ─ APScheduler 定时任务（每日简报邮件）                          │
└───────┬──────────────────┬───────────────────┬─────────────────────────┘
        │                  │                   │
   SQLite（业务数据）   ChromaDB（向量检索）  LLM API（DeepSeek 等）
   题目/答题/笔记/      bge-small-zh 向量     OpenAI 兼容协议
   快照/设置/资讯
```

### 目录结构

```
A4S/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口、CORS、生命周期
│   │   ├── config.py / db.py    # 配置与数据库会话
│   │   ├── models.py            # SQLAlchemy 模型（含 Snapshot 快照表）
│   │   ├── llm.py / rag.py      # LLM 客户端与 RAG 检索封装
│   │   ├── *_service.py         # 各业务服务（问答/出题/报告/规划/简报…）
│   │   ├── scheduler.py         # APScheduler 定时任务
│   │   └── routers/             # API 路由
│   ├── data/                    # SQLite、ChromaDB、模型缓存（git 忽略）
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api.ts               # 接口类型与请求封装
│   │   ├── index.css            # 设计 token 与全局样式
│   │   ├── components/Sidebar.tsx
│   │   └── pages/               # 8 个功能页面
│   └── package.json
├── docs/screenshots/            # 功能截图
└── README.md
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- 一个 OpenAI 兼容的 LLM API Key（默认 DeepSeek）

### 1. 启动后端

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env       # 填入 OPENAI_API_KEY 等配置
python -m uvicorn app.main:app --port 8000
```

首次运行会自动下载 Embedding 模型到 `backend/data/models`（已配置 HuggingFace 国内镜像）。后端启动后自动建表，接口文档见 `http://localhost:8000/docs`。

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 `http://localhost:5173` 即可使用（Vite 已配置 `/api` 代理到 8000 端口）。

### 3. 使用流程

1. 在「知识库」创建主题并上传学习资料
2. 在「问答」基于资料提问，或在「复习」中出题作答
3. 积累答题数据后，在「报告」「规划」页点击生成按钮获得诊断与行动日历
4. 在「设置」中配置邮箱与简报时间，开启每日邮件推送

## 配置说明

所有配置通过 `backend/.env` 管理（详见 `.env.example`）：

| 变量 | 说明 |
| --- | --- |
| `OPENAI_API_KEY` / `OPENAI_BASE_URL` / `LLM_MODEL` | OpenAI 兼容 LLM 接入 |
| `EMBEDDING_MODEL` | 本地向量模型，默认 `BAAI/bge-small-zh-v1.5` |
| `HF_ENDPOINT` | HuggingFace 镜像，国内默认 `hf-mirror.com` |
| `SMTP_*` | 邮件简报的 SMTP 配置，留空则不发送 |

## 设计说明

- 报告与规划采用**快照表（Snapshot）**持久化：`GET` 只读取最近快照，`POST /generate` 才调用 LLM 重新生成，从根本上消除"打开页面一直加载"的问题
- 规划 LLM 输出 `{task, steps[]}` 结构，前端以编号时间线渲染；解析层兼容历史字符串格式，并提供规则化兜底
- 全站颜色、圆角、阴影、缓动均由 `index.css` 中的 CSS 变量统一管理，禁止组件内硬编码色值
