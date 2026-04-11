# 数据源与分析引擎规则

## 适用范围

- `tradingagents/agents/`
- `tradingagents/graph/`
- `tradingagents/dataflows/`
- `tradingagents/config/`
- `tradingagents/utils/`
- `app/services/data_sources/`

## 核心原则

- 分析能力优先复用核心引擎，不在 Web 层重写推理逻辑
- 数据获取优先走统一数据源和适配层，不直接在上层模块临时拼接第三方调用
- 多市场能力必须保持 CN/HK/US 的统一语义，不要只修单一市场路径而忽略其他市场

## Agent 与图编排规则

- 智能体角色定义优先放在 `tradingagents/agents/`
- 多角色协作、辩论、信号汇总、状态流转优先放在 `tradingagents/graph/`
- 如果是单个分析师能力增强，优先在对应 analyst 或 utils 内实现
- 如果是跨角色流程变化，优先改 graph 层，不要把流程分支散落到 API 层

## 数据流规则

- 新闻、技术指标、行情、财务等数据处理优先进入 `tradingagents/dataflows/`
- 数据源接入和优先级管理优先进入 `app/services/data_sources/` 或已有统一数据服务
- 新数据源落地前，需要先明确:
  - 支持的市场
  - 支持的数据类型
  - 字段标准化方式
  - 降级与回退策略

## 字段与标准化规则

- 股票代码、市场标识、交易所、货币、时区应保持统一命名和映射
- 涉及历史行情、实时行情、财务指标时，新增字段必须评估对现有集合与前端消费的影响
- 不要引入只在单个调用链内部可用的临时字段命名

## 数据源改动规则

- 修改 AkShare、Tushare、BaoStock 适配逻辑时，要同步考虑:
  - 现有 manager 的优先级选择
  - 数据一致性检查
  - 缓存命中逻辑
  - 同步任务与按需查询两条链路

- 新增数据源时，优先遵循 `base.py` 与 `manager.py` 的现有扩展方式。

## 新闻与社媒规则

- 新闻过滤、质量评估、情绪分析要优先复用 `tradingagents/dataflows/news/` 和 `tradingagents/utils/news_filter*.py`
- 不要在业务层复制一套新闻评分和筛选规则
- 新增新闻源时，要先确认与现有新闻数据结构兼容

## 缓存与性能规则

- 高频查询优先考虑已有缓存层、文件缓存、Redis 或数据库索引
- 不要为了局部修复绕过现有缓存策略，导致同一数据出现两套时效标准
- 批量同步、批量分析、历史回填要优先考虑限流、重试和数据幂等

## 新增分析/数据能力的最小交付要求

1. 明确接入点是 agent、graph、dataflow 还是 adapter。
2. 明确字段标准化策略。
3. 明确市场覆盖范围。
4. 明确缓存和回退策略。
5. 明确测试或验证路径。
6. 更新功能文档或规则索引。
