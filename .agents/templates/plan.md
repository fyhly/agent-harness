# Plan：<Issue 标题>

## 元数据

- ID：`<复用对应 Issue ID>`
- Issue：`<../issues/<同一 ISSUE-ID>.md 相对链接>`
- 父 Work Item：`<父级主记录相对链接>`
- Work Item 类型：`<Requirement|Bug|Incident|Tech Debt|Maintenance>`
- Milestone：`<新日期型 Requirement 的唯一 Milestone README 相对链接；旧 Requirement 与其他四类填 NONE>`
- Service / Workspace：`<已确认目标或 UNKNOWN>`
- 状态：`<DRAFT|READY|BLOCKED|SUPERSEDED>`
- Author / Developer：`<执行者或 UNKNOWN>`
- Reviewer：`<执行者或 UNKNOWN>`
- 更新日期：`<YYYY-MM-DD>`

本 Plan 文件是 Plan 当前状态的权威来源。Plan 必须复用 Issue ID，且文件名必须与对应 Issue 文件名相同；Issue ID 的日期或序号格式由父 Work Item 类型决定。

## 目标与输入 Evidence

- 目标：`<重述 Issue 级结果>`
- 输入版本：`<父 Work Item、Issue，以及适用的 Solution / Milestone 的 Revision、Digest、Commit 或 UNKNOWN>`
- Evidence：`<已验证事实和引用或 UNKNOWN>`

## 范围

### 范围内

- `<本 Plan 负责的行为、模块或接口>`

### 非目标

- `<明确不处理的内容>`

## 前置条件与假设

- 前置条件：`<已验证条件或 UNKNOWN>`
- 假设：`<待验证假设或 NONE>`

## 技术方案

<描述满足目标的最小实现、关键取舍和依据。>

## 受影响面

- 模块或组件：`<目标或 UNKNOWN>`
- API：`<变更、NONE 或 UNKNOWN>`
- 事件：`<变更、NONE 或 UNKNOWN>`
- 数据库或数据模型：`<变更、NONE 或 UNKNOWN>`
- 外部行为：`<变更、NONE 或 UNKNOWN>`

## 实施步骤

1. `<有界且可验证的动作>`

## 测试方案

| 验收标准或风险 | 执行角色 | 测试层级 | 计划检查 | 预期 Evidence |
| --- | --- | --- | --- | --- |
| `<标准>` | `<Developer|Tester>` | `<单元|集成|契约|E2E|回归|场景>` | `<命令或过程>` | `<结果或产物>` |

计划检查不是成功 Evidence；实际命令、结果、时间和绑定 SHA 必须在执行后记录到正式交付产物。

## 依赖与顺序

- depends_on：`<Issue ID 列表、NONE 或 UNKNOWN>`
- 必需顺序：`<约束或 NONE>`

## 风险、迁移与回滚

- 风险：`<风险或 UNKNOWN>` — 缓解：`<动作或 UNKNOWN>`
- 迁移：`<步骤、NONE 或 UNKNOWN>`
- 回滚触发条件：`<条件或 UNKNOWN>`
- 回滚动作与验证：`<动作和可观察恢复状态或 UNKNOWN>`

## Developer Self Review

- [ ] 变更仅覆盖允许范围。
- [ ] 每项验收标准都有计划验证，并在执行后附真实 Evidence。
- [ ] UNKNOWN、未配置、未运行和失败状态均如实保留。
- [ ] 未将计划、空结果或历史 Evidence 表述为当前成功。
- [ ] 文档、迁移和回滚信息已按实际影响更新。

## 完成定义

- [ ] 实现和自动化检查完成并绑定当前 Commit。
- [ ] Developer Self Review 完成。
- [ ] Independent Review 和 Testing 由指定独立角色完成并有当前 Evidence。
- [ ] 必需交付 Gate 已完成，或明确记录阻塞/不适用及 Evidence。

## 待决问题

- [ ] `<问题或 NONE>`
