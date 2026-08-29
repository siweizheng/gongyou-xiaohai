# 工友小海 · 面向建筑一线工人的多智能体安全协作伙伴

**第一届“海之子”杯 AI 智能体挑战计划 · 参赛作品**

> 主题：为人民建好房，为工友谋幸福
> 方向：面向一线产业工人的 AI 智能体
> 核心场景：**安全守护** —— 拍照识别隐患 + 语音问答
> 最终提交标题：**工友小海：面向建筑一线工人的多智能体安全协作伙伴**

---

## 一句话定位

**工友小海** 是一个面向建筑一线产业工人的语音优先 AI 智能伙伴。它不是给管理者看的“智慧工地看板”，而是站在工友视角，真正解决他们在工地上的安全、技能、权益、生活和情绪问题。

## 项目亮点

- **安全守护核心**：拍照识别隐患，输出风险等级与整改建议
- **语音优先交互**：支持语音输入与语音播报，适合工地场景
- **五大智能体**：安全守护 / 技能学堂 / 权益助手 / 生活管家 / 知心陪伴
- **RAG 知识库**：安全规程、施工技能、劳动权益三套知识沉淀
- **安全驾驶舱**：今日安全指数、待整改隐患、学习进度、当前工种与重点风险
- **AI + 人工闭环**：巡检报告、风险分级、安全员复核、整改、再次复查
- **班前 3 分钟晨会**：按工种和作业内容生成提醒、检查清单与班前三问
- **多任务编排**：复杂问题按风险优先级协同调度安全、权益、技能等智能体
- **可离线演示**：没有 API Key 时自动进入 Mock 模式，不影响提交与展示
- **工程化完整**：后端、前端、测试、持久化、热加载都已完成

## 项目结构

```
gongyou-xiaohai/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── main.py           # 接口入口（/api/chat /api/upload /api/health /api/knowledge/reload）
│   │   ├── config.py         # 配置（DashScope API Key、模型、Mock 模式）
│   │   ├── schemas.py        # 数据模型
│   │   ├── agents/           # 五大智能体 + 编排中枢
│   │   │   ├── orchestrator.py   # 意图识别 + 路由分发
│   │   │   ├── safety_agent.py   # 安全守护（含图文联合识别）
│   │   │   ├── skill_agent.py    # 技能学堂
│   │   │   ├── rights_agent.py   # 权益助手
│   │   │   ├── life_agent.py     # 生活管家
│   │   │   └── companion_agent.py# 知心陪伴
│   │   ├── services/
│   │   │   ├── llm.py            # DashScope OpenAI 兼容封装（含 Mock 降级）
│   │   │   ├── rag.py            # RAG 知识库检索
│   │   │   ├── collaboration.py  # 可解释协同工作流
│   │   │   ├── workflow.py        # 巡检报告与整改闭环
│   │   │   ├── memory.py          # 会话记忆与工友画像
│   │   │   └── persistence.py    # SQLite 持久化存储
│   │   ├── knowledge/            # RAG 知识库（Markdown）
│   │       ├── safety_rules.md   # 安全规程
│   │       ├── skill_qa.md       # 施工技能
│   │       └── rights_law.md     # 劳动权益法规
│   ├── tests/                    # 单元测试
│   ├── run.py                    # 启动脚本
│   └── requirements.txt
├── frontend/                 # React 前端（语音优先 UI）
│   └── src/
│       ├── App.jsx           # 状态管理 / 对话逻辑
│       ├── scenes.js         # 五大场景配置
│       └── components/       # 驾驶舱/语音/拍照/协同过程/巡检报告/晨会组件
├── docs/                     # 参赛文档
│   ├── 项目技术说明.md
│   ├── 演示视频脚本.md
│   └── AI应用履历表.md
├── .gitignore
├── README.md
└── start.bat                 # Windows 一键启动
```

## 快速启动

### 1. 后端（Python 3.10+）

```bash
cd backend
pip install -r requirements.txt

# 配置 API Key（可选，不配置则进入离线 Mock 演示模式）
copy .env.example .env     # 填入 DASHSCOPE_API_KEY

python run.py              # 启动 http://localhost:8000
```

### 2. 前端（Node 18+）

```bash
cd frontend
npm install
npm run dev                # 启动 http://localhost:5173
```

### 3. Windows 一键启动

双击根目录 `start.bat`，自动启动后端和前端。

## 评审维度对照

| 评审维度 | 本项目的体现 |
|---|---|
| 场景创意价值 | 面向工友反向服务，真实痛点明确，主题契合度高 |
| AI 协同能力 | 多轮会话记忆、用户画像、多任务 Agent 编排、可解释工作流、知识库兜底、敏感话题与心理危机处理 |
| 技术创新能力 | 多智能体编排 + Qwen-VL 图文识别 + RAG 知识库 + 风险分级 + AI/安全员整改闭环 + 语音交互 + SQLite 持久化 |

## 当前状态

- 后端接口已通过联调验证
- 前端已通过构建
- 单元测试：`36 passed, 1 skipped`
- 已具备直接提交参赛的完整原型

## 免责声明

本项目为竞赛演示作品，知识库内容供学习参考，具体以国家法律法规、行业标准及项目现场管理规定为准。
