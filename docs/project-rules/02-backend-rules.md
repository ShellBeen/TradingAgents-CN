# 后端开发规则

## 适用范围

- `app/main.py`
- `app/routers/`
- `app/services/`
- `app/core/`
- `app/middleware/`
- `app/worker/`

## 分层约束

### 路由层

- 路由文件统一放在 `app/routers/`
- 路由职责只包含参数接收、权限校验、响应封装、调用服务
- 路由中允许保留少量输入格式转换，但不应承载核心业务

### 服务层

- 业务逻辑优先放在 `app/services/`
- 涉及多个数据源、多个集合、多个步骤编排的逻辑必须进入服务层
- 可以按领域拆到子目录，例如 `app/services/data_sources/`、`app/services/database/`、`app/services/queue/`

### 核心基础层

- 配置、数据库连接、统一响应、日志、限流、中间件放在 `app/core/` 或 `app/middleware/`
- 不要在业务服务中重复创建配置读取和数据库初始化逻辑

## 路由归属规则

- 分析相关接口: `analysis.py`、`reports.py`、`queue.py`
- 股票和行情查询: `stocks.py`、`stock_data.py`、`multi_market_stocks.py`
- 数据同步: `sync.py`、`multi_source_sync.py`、`stock_sync.py`、`historical_data.py`、`financial_data.py`
- 配置与能力管理: `config.py`、`system_config.py`、`model_capabilities.py`、`cache.py`
- 用户与审计: `auth_db.py`、`notifications.py`、`operation_logs.py`、`logs.py`
- 系统管理: `database.py`、`scheduler.py`

新增接口前，先判断能否并入以上既有路由文件；仅在职责明显独立时再新增文件。

## 服务实现规则

- 优先复用已有服务，例如 `analysis_service.py`、`queue_service.py`、`screening_service.py`、`config_service.py`
- 与数据库清理、备份、序列化相关的逻辑优先放入 `app/services/database/`
- 与数据源适配、优先级管理、对账相关的逻辑优先放入 `app/services/data_sources/`
- 与进度跟踪、日志推送相关的逻辑优先放入 `app/services/progress/` 或现有进度服务

## 配置规则

- 运行时基础配置从 `app/core/config.py` 进入
- 动态系统配置优先走 `config_service.py` / `config_provider.py`
- 如果改动会影响 `tradingagents` 核心运行参数，需要同时检查 `app/core/config_bridge.py`

不要在业务代码里散落直接读取环境变量的逻辑；优先从统一配置对象或配置服务获取。

## 异步任务与进度反馈规则

- 可能耗时的分析、同步、导出任务，不应阻塞普通请求线程
- 已有任务队列、SSE、WebSocket、进度跟踪能力时，应接入现有机制
- 任务状态、日志、通知要尽量保持一致，不要只做一半链路

涉及以下场景时，默认需要评估队列和进度反馈：

- 批量分析
- 多源同步
- 历史数据回填
- 报告导出
- 定时任务执行

## 数据库与日志规则

- 集合结构、索引、字段标准化变更，需要同步考虑读路径、写路径、历史兼容和修复脚本
- 重要后台操作优先接入操作日志链路
- 与故障排查强相关的能力，应复用统一日志体系，不要另起一套打印风格

## 新增后端功能的最小交付要求

1. 明确路由归属。
2. 明确服务归属。
3. 处理成功和失败返回。
4. 必要时接入任务状态与日志。
5. 补一条可回归测试或最小验证脚本。
6. 更新对应文档索引。
