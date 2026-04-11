# 前端开发规则

## 适用范围

- `frontend/src/router/`
- `frontend/src/views/`
- `frontend/src/components/`
- `frontend/src/api/`
- `frontend/src/stores/`
- `frontend/src/utils/`

## 页面与组件边界

### 页面

- 页面级功能放在 `frontend/src/views/`
- 一个业务模块应优先对应一个 `views/<Module>/` 目录
- 页面负责布局、路由参数处理、调用 API、状态协调

### 组件

- 可复用 UI 单元放在 `frontend/src/components/`
- 仪表板、同步、布局等已有分组应持续复用，不要在页面里复制大段相同组件逻辑

## 路由规则

- 路由统一定义在 `frontend/src/router/index.ts`
- 新增页面必须显式声明是否需要登录、是否显示菜单、页面标题和跳转关系
- 与已有模块语义一致的页面优先挂到现有一级路由下

当前主要路由域包括：

- `/dashboard`
- `/analysis`
- `/screening`
- `/favorites`
- `/learning`
- `/stocks`
- `/tasks`
- `/reports`
- `/settings`

## API 调用规则

- 所有后端请求统一通过 `frontend/src/api/` 封装
- 页面和组件不应直接拼接请求地址
- 新增 API 文件前先判断能否并入现有领域文件，例如 `analysis.ts`、`screening.ts`、`stocks.ts`、`sync.ts`、`config.ts`

## 模块归属建议

- 分析相关页面: `views/Analysis/`
- 报告、Token 统计: `views/Reports/`
- 系统运维与管理: `views/System/`
- 设置和配置: `views/Settings/`
- 股票详情、筛选、自选股: `views/Stocks/`、`views/Screening/`、`views/Favorites/`

## 状态与交互规则

- 认证态、应用级状态优先复用现有 store
- 长耗时操作要有明确的加载、失败、重试和完成反馈
- 如果后端已有任务中心或进度接口，前端不要再私造一套轮询协议

## UI 约束

- 保持当前管理后台式信息结构，不要引入与现有设计完全割裂的交互模式
- 设置页、系统页、任务页、报告页已经形成现有信息架构，新增功能优先归并，不要轻易新建顶层导航
- 需要跨模块复用的弹窗、卡片、表格逻辑，应优先沉淀到 `components/`

## 新增前端功能的最小交付要求

1. 路由已登记。
2. API 已封装。
3. 页面职责清晰，复用组件而非堆叠实现。
4. 加载态、错误态、空态可用。
5. 与后端返回字段保持一致。
6. 对应文档索引已更新。
