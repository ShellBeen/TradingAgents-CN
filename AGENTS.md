# TradingAgents-CN — AI 协作规则

## 项目概述

TradingAgents-CN 是一个面向中文用户的**多智能体与大模型股票分析学习平台**（版本 v1.0.0-preview）。

- **后端**: FastAPI + Uvicorn，Python 3.10+
- **前端**: Vue 3 + Vite + TypeScript + Element Plus
- **数据库**: MongoDB + Redis
- **核心引擎**: `tradingagents/`（多智能体、图编排、数据流）
- **实时通信**: SSE + WebSocket + 任务队列
- **数据源**: Tushare、AkShare、BaoStock、yfinance、finnhub、eodhd
- **AI/LLM**: LangGraph、LangChain、OpenAI、Google Gemini、DeepSeek、DashScope 等

> ⚠️ 本项目仅用于研究与教育目的，不构成投资建议。

---

## 目录边界（职责与禁止事项）

| 目录 | 职责 | 禁止事项 |
|------|------|----------|
| `app/` | FastAPI 后端、接口层、服务层、任务调度、系统管理 | 不要把复杂业务逻辑直接塞进路由函数；不要把前端展示逻辑写进后端服务 |
| `frontend/` | Vue 3 SPA 前端，页面在 `views/`，组件在 `components/`，API 封装在 `api/` | 不要在视图文件中硬编码后端 URL；不要绕过 `api/` 目录直接发请求 |
| `tradingagents/` | 分析核心引擎：智能体、图编排、数据流、配置、工具与适配层 | 不要在 `app/` 或 `frontend/` 中复制一份分析逻辑实现 |
| `docs/` | 项目说明、架构设计、功能文档、运维和故障排查 | 不要只改代码不更新文档索引；不要把临时排查记录混入长期文档入口 |
| `tests/` | 回归验证、接口验证、数据流程验证、问题复现 | — |
| `cli/` | 命令行工具入口（akshare/tushare/baostock 初始化） | — |
| `web/` | 旧版 Streamlit Web 界面（保留兼容） | 新功能优先落在 `app/` + `frontend/` |
| `config/` | 运行时配置文件（settings.json、models.json、pricing.json、logging.toml） | 不要在业务代码里散落直接读取环境变量的逻辑 |

### 功能落点约束

- 面向终端用户的页面和交互 → `frontend/`
- 面向 HTTP/WS/SSE 的对外接口 → `app/routers/`
- 面向业务编排和数据库读写 → `app/services/`
- 面向分析智能体、数据流和策略推理 → `tradingagents/`
- 面向长期维护说明 → `docs/`

---

## 后端规则（`app/`）

### 分层约束

- **路由层** (`app/routers/`): 只负责参数接收、权限校验、响应封装、调用服务。允许少量输入格式转换，不承载核心业务。
- **服务层** (`app/services/`): 业务逻辑优先放在这里。涉及多个数据源/集合/步骤编排的逻辑必须进入服务层。可按领域拆分子目录，如 `data_sources/`、`database/`、`progress/`。
- **核心基础层** (`app/core/`、`app/middleware/`): 配置、数据库连接、统一响应、日志、限流、中间件。禁止在业务服务中重复创建配置读取和数据库初始化逻辑。

### 路由归属速查

- 分析相关: `analysis.py`、`reports.py`、`queue.py`
- 股票和行情查询: `stocks.py`、`stock_data.py`、`multi_market_stocks.py`
- 数据同步: `sync.py`、`multi_source_sync.py`、`stock_sync.py`、`historical_data.py`、`financial_data.py`
- 配置与能力管理: `config.py`、`system_config.py`、`model_capabilities.py`、`cache.py`
- 用户与审计: `auth_db.py`、`notifications.py`、`operation_logs.py`、`logs.py`
- 系统管理: `database.py`、`scheduler.py`

> 新增接口前，先判断能否并入以上既有路由文件；仅在职责明显独立时再新增文件。

### 配置规则

- 运行时基础配置从 `app/core/config.py` 进入
- 动态系统配置优先走 `config_service.py` / `config_provider.py`
- 如果改动会影响 `tradingagents` 核心运行参数，需要同时检查 `app/core/config_bridge.py`
- **禁止**在业务代码里散落直接读取环境变量的逻辑

### 异步任务与进度反馈

- 可能耗时的分析、同步、导出任务，不应阻塞普通请求线程
- 已有任务队列、SSE、WebSocket、进度跟踪能力时，应接入现有机制
- 任务状态、日志、通知要尽量保持一致，不要只做一半链路
- 以下场景默认需要评估队列和进度反馈：批量分析、多源同步、历史数据回填、报告导出、定时任务执行

### 数据库与日志规则

- 集合结构、索引、字段标准化变更，需要同步考虑读路径、写路径、历史兼容和修复脚本
- 重要后台操作优先接入操作日志链路
- 与故障排查强相关的能力，应复用统一日志体系，不要另起一套打印风格

---

## 前端规则（`frontend/src/`）

### 页面与组件边界

- **页面** (`views/`): 页面级功能，负责布局、路由参数处理、调用 API、状态协调。一个业务模块优先对应一个 `views/<Module>/` 目录。
- **组件** (`components/`): 可复用 UI 单元。仪表板、同步、布局等已有分组应持续复用，不要在页面里复制大段相同组件逻辑。

### 路由规则

- 路由统一定义在 `frontend/src/router/index.ts`
- 新增页面必须显式声明：是否需要登录、是否显示菜单、页面标题和跳转关系
- 与已有模块语义一致的页面优先挂到现有一级路由下
- 当前主要路由域: `/dashboard`、`/analysis`、`/screening`、`/favorites`、`/learning`、`/stocks`、`/tasks`、`/reports`、`/settings`

### API 调用规则

- 所有后端请求统一通过 `frontend/src/api/` 封装
- 页面和组件不应直接拼接请求地址
- 新增 API 文件前先判断能否并入现有领域文件，例如 `analysis.ts`、`screening.ts`、`stocks.ts`、`sync.ts`、`config.ts`

### 状态与交互规则

- 认证态、应用级状态优先复用现有 store（Pinia）
- 长耗时操作要有明确的加载、失败、重试和完成反馈
- 如果后端已有任务中心或进度接口，前端不要再私造一套轮询协议

### UI 约束

- 保持当前管理后台式信息结构，不要引入与现有设计完全割裂的交互模式
- 设置页、系统页、任务页、报告页已经形成现有信息架构，新增功能优先归并，不要轻易新建顶层导航
- 需要跨模块复用的弹窗、卡片、表格逻辑，应优先沉淀到 `components/`

---

## 数据引擎规则（`tradingagents/`）

### 核心原则

- 分析能力优先复用核心引擎，不在 Web 层重写推理逻辑
- 数据获取优先走统一数据源和适配层，不直接在上层模块临时拼接第三方调用
- 多市场能力必须保持 CN/HK/US 的统一语义，不要只修单一市场路径而忽略其他市场

### Agent 与图编排

- 智能体角色定义 → `tradingagents/agents/`
- 多角色协作、辩论、信号汇总、状态流转 → `tradingagents/graph/`
- 单个分析师能力增强 → 在对应 analyst 或 utils 内实现
- 跨角色流程变化 → 优先改 graph 层，不要把流程分支散落到 API 层

### 数据流规则

- 新闻、技术指标、行情、财务等数据处理 → `tradingagents/dataflows/`
- 数据源接入和优先级管理 → `app/services/data_sources/` 或已有统一数据服务
- 新数据源落地前，需明确：支持的市场、支持的数据类型、字段标准化方式、降级与回退策略

### 字段与标准化

- 股票代码、市场标识、交易所、货币、时区应保持统一命名和映射
- 涉及历史行情、实时行情、财务指标时，新增字段必须评估对现有集合与前端消费的影响
- 不要引入只在单个调用链内部可用的临时字段命名

### 数据源改动规则

- 修改 AkShare、Tushare、BaoStock 适配逻辑时，要同步考虑：现有 manager 的优先级选择、数据一致性检查、缓存命中逻辑、同步任务与按需查询两条链路
- 新增数据源时，优先遵循 `base.py` 与 `manager.py` 的现有扩展方式

### 新闻与社媒

- 新闻过滤、质量评估、情绪分析优先复用 `tradingagents/dataflows/news/` 和 `tradingagents/utils/news_filter*.py`
- 不要在业务层复制一套新闻评分和筛选规则
- 新增新闻源时，要先确认与现有新闻数据结构兼容

### 缓存与性能

- 高频查询优先考虑已有缓存层、文件缓存、Redis 或数据库索引
- 不要为了局部修复绕过现有缓存策略，导致同一数据出现两套时效标准
- 批量同步、批量分析、历史回填要优先考虑限流、重试和数据幂等

---

## 技术栈约束

新增能力应优先延续既有技术栈，除非现有架构无法承载；不要轻易引入第二套同类基础设施。

| 领域 | 主要技术 |
|------|----------|
| 后端框架 | FastAPI + Pydantic v2 + Uvicorn |
| 前端框架 | Vue 3 + Vite + TypeScript + Element Plus + Pinia + Vue Router |
| 数据库 | MongoDB (motor/pymongo) + Redis |
| 任务调度 | APScheduler |
| 实时通信 | SSE (sse-starlette) + WebSocket |
| AI/LLM | LangGraph + LangChain + OpenAI SDK |
| 数据源 | akshare、baostock、tushare、yfinance、finnhub、eodhd |
| 文档导出 | markdown、python-docx、pdfkit (wkhtmltopdf) |
| 日志 | concurrent-log-handler + toml 配置 |

---

## 许可证与目录边界

- `app/` 和 `frontend/` 在当前仓库中属于**专有组件**（需商业授权），其余大量代码与文档采用 **Apache 2.0**
- 涉及跨目录搬迁、抽取公共模块、复制实现时，必须先确认是否会破坏当前许可证边界

---

## 交付与变更检查清单

任何可提交的功能改动、Bug 修复、重构和文档更新，提交前自检：

### 功能定位
- [ ] 已在 `docs/project-rules/INDEX.md` 找到对应功能域
- [ ] 遵守对应规则文件的目录边界和职责边界

### 代码完整性
- [ ] 后端改动同时考虑：路由、服务、配置、日志、权限
- [ ] 前端改动同时考虑：路由、API 封装、加载态、错误态
- [ ] 数据层改动同时考虑：字段兼容、缓存、索引、同步链路

### 影响面
- [ ] 是否影响多市场能力（CN/HK/US）
- [ ] 是否影响任务中心、报告、通知、日志
- [ ] 是否影响数据库已有数据或历史文档

### 文档更新
出现以下任一情况时，必须更新文档：
- 新增功能 / 变更用户可见行为 / 变更接口路径或字段 / 变更配置方式 / 变更同步或调度策略 / 变更数据库结构或索引

### 测试与验证
- [ ] 修复缺陷时，优先补能复现该问题的最小测试
- [ ] 新功能至少提供一种可执行验证方式（自动化测试 / 脚本验证 / 明确的手工验证步骤）

### 不应出现的交付问题
- 只改前端不改 API 契约，导致字段不一致
- 只改路由不抽服务，导致路由变成业务黑洞
- 只改某个数据源适配器，不检查统一数据管理和缓存
- 只改代码不更新索引，导致后续无法快速定位功能
- 只修当前页面，不检查任务、报告、通知、日志等旁路影响

---

## 变更入口速查

| 变更目标 | 第一阅读文件 |
|----------|-------------|
| 新增页面 | `frontend/src/router/index.ts` → `frontend/src/views/` → `03-frontend-rules.md` |
| 新增 API | `app/routers/` → `app/services/` → `02-backend-rules.md` |
| 修改分析链路 | `tradingagents/agents/` → `tradingagents/graph/` → `04-data-agent-rules.md` |
| 修改数据同步 | `app/routers/*sync*.py` → `app/services/data_sources/` → `04-data-agent-rules.md` |
| 交付完整功能 | `05-delivery-rules.md` |

---

> 本文件是 `docs/project-rules/` 的汇总浓缩版。如需查看完整规则细节，请阅读该目录下的原始文档。
