# 项目规则约束索引

本目录用于沉淀 TradingAgents-CN 的项目级规则约束，目标是让开发者或 AI 协作工具在修改代码前，先通过一个索引文件快速定位功能域、主要代码入口和对应规则文档。

## 使用方式

1. 先从本文件确认目标功能属于哪个功能域。
2. 再阅读对应规则文档，确认代码入口、边界和变更约束。
3. 实施改动后，按 [05-delivery-rules.md](./05-delivery-rules.md) 做自检。

## 功能索引

| 功能域 | 主要职责 | 后端入口 | 前端入口 | 核心引擎/数据层 | 规则文档 |
|------|------|------|------|------|------|
| 项目总览与边界 | 技术栈、目录边界、许可证边界、文档协作 | `app/main.py` | `frontend/src/router/index.ts` | `tradingagents/` | [01-repo-overview.md](./01-repo-overview.md) |
| 分析与任务流 | 单股分析、批量分析、任务中心、报告产出 | `app/routers/analysis.py` `app/routers/queue.py` `app/routers/reports.py` | `frontend/src/views/Analysis/` `frontend/src/views/Tasks/` `frontend/src/views/Reports/` | `tradingagents/agents/` `tradingagents/graph/` | [02-backend-rules.md](./02-backend-rules.md) [04-data-agent-rules.md](./04-data-agent-rules.md) |
| 股票筛选与股票详情 | 多条件筛选、详情页、个股查询 | `app/routers/screening.py` `app/routers/stocks.py` `app/routers/stock_data.py` | `frontend/src/views/Screening/` `frontend/src/views/Stocks/` | `app/services/screening_service.py` `app/services/stock_data_service.py` | [02-backend-rules.md](./02-backend-rules.md) [03-frontend-rules.md](./03-frontend-rules.md) |
| 自选股与标签 | 自选股分组、标签管理、收藏关系 | `app/routers/favorites.py` `app/routers/tags.py` | `frontend/src/views/Favorites/` | `app/services/favorites_service.py` `app/services/tags_service.py` | [02-backend-rules.md](./02-backend-rules.md) [03-frontend-rules.md](./03-frontend-rules.md) |
| 数据同步与数据源 | Tushare/AkShare/BaoStock、多源同步、历史/财务/行情同步 | `app/routers/sync.py` `app/routers/multi_source_sync.py` `app/routers/stock_sync.py` `app/routers/historical_data.py` `app/routers/financial_data.py` | `frontend/src/views/System/MultiSourceSync.vue` | `app/services/data_sources/` `tradingagents/dataflows/` | [02-backend-rules.md](./02-backend-rules.md) [04-data-agent-rules.md](./04-data-agent-rules.md) |
| 新闻与社媒分析 | 新闻抓取、社媒数据、新闻分析质量与情绪 | `app/routers/news_data.py` `app/routers/social_media.py` `app/routers/internal_messages.py` | 相关入口分散在仪表板、分析、学习中心 | `tradingagents/dataflows/news/` `tradingagents/utils/news_filter*.py` | [04-data-agent-rules.md](./04-data-agent-rules.md) |
| 模拟交易 | 持仓、买卖、交易记录、报告联动 | `app/routers/paper.py` | `frontend/src/views/PaperTrading/` | `app/services/` 相关交易服务 | [02-backend-rules.md](./02-backend-rules.md) [03-frontend-rules.md](./03-frontend-rules.md) |
| 配置与模型能力 | 系统设置、LLM 配置、模型能力、缓存、统计 | `app/routers/config.py` `app/routers/system_config.py` `app/routers/model_capabilities.py` `app/routers/cache.py` `app/routers/usage_statistics.py` | `frontend/src/views/Settings/` | `app/services/config_service.py` `app/services/model_capability_service.py` | [02-backend-rules.md](./02-backend-rules.md) [03-frontend-rules.md](./03-frontend-rules.md) |
| 用户、认证与审计 | 登录、用户、通知、操作日志、系统管理 | `app/routers/auth_db.py` `app/routers/notifications.py` `app/routers/operation_logs.py` `app/routers/logs.py` `app/routers/database.py` `app/routers/scheduler.py` | `frontend/src/views/Auth/` `frontend/src/views/System/` | `app/middleware/operation_log_middleware.py` `app/services/user_service.py` | [02-backend-rules.md](./02-backend-rules.md) [03-frontend-rules.md](./03-frontend-rules.md) |

## 目录建议

- 新增后端接口时，优先放入已有 `app/routers/*.py` 和对应 `app/services/*.py`，不要绕过服务层直接堆在路由里。
- 新增前端页面时，优先放入 `frontend/src/views/`，复用组件放入 `frontend/src/components/`，接口调用统一进入 `frontend/src/api/`。
- 新增分析或数据能力时，优先复用 `tradingagents/agents/`、`tradingagents/graph/`、`tradingagents/dataflows/`，避免在 Web 层重复实现一套逻辑。
- 新增项目说明或功能文档时，先判断是否应该放入 `docs/features/`、`docs/guides/`、`docs/architecture/`，并同步更新索引。

## 变更入口速查

- 想加一个新页面: 先看 `frontend/src/router/index.ts`、对应 `views/` 目录、`03-frontend-rules.md`
- 想加一个新 API: 先看 `app/routers/`、`app/services/`、`02-backend-rules.md`
- 想改分析链路: 先看 `tradingagents/agents/`、`tradingagents/graph/`、`04-data-agent-rules.md`
- 想改数据同步: 先看 `app/routers/*sync*.py`、`app/services/data_sources/`、`04-data-agent-rules.md`
- 想交付完整功能: 先看 `05-delivery-rules.md`
