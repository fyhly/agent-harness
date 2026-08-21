# 就绪定义（Definition of Ready）

## 目的

定义 Work Item、Issue 和 Plan 进入规划或开发前必须具备的最小信息。DoR 只判断
“是否可以安全开始”，不代表实现正确或交付完成。

## 通用条件

所有 Work Item 必须满足：

- 已由 [Intake Workflow](../workflows/intake.md) 归入且只归入五类入口之一；
- 目标、范围、非目标和可验证的验收标准明确；
- 已知约束、依赖、风险和证据来源已记录，未知项被显式标记；
- 产品、架构或范围冲突已按 [Human Decision](human-decision.md) 解决或阻塞；
- 产物归属于父 Work Item，不创建全局 Issue、Plan 或 Release；
- 不依赖猜测的系统事实、服务职责或外部 Provider 状态。

## 分类条件

### 需求（Requirement）

使用 [Requirement 模板](../templates/requirement.md)。必须明确用户或业务结果、目标行为、
范围、非目标、验收标准，以及仍需决策的产品行为。

### 缺陷（Bug）

使用 [Bug 模板](../templates/bug.md)。必须记录预期行为、实际行为、影响范围、可复现步骤
或无法复现的证据、严重性，以及预期的回归验证方式。

### 事故（Incident）

使用 [Incident 模板](../templates/incident.md)。必须记录当前影响、严重性、时间线起点、
服务是否稳定和下一项止血动作。正在发生的 Incident 不因缺少完整根因或完整字段而延误可逆的
止血；高风险或 Production 动作仍受 [Human Decision](human-decision.md) 约束。

### 技术债（Tech Debt）

使用 [Tech Debt 模板](../templates/tech-debt.md)。必须给出债务证据、当前成本或风险、
期望改善指标、必须保持的外部行为和明确边界。行为改变应改走 Requirement。

### 维护（Maintenance）

使用 [Maintenance 模板](../templates/maintenance.md)。必须明确维护对象、当前与目标状态、
驱动因素、兼容性约束、迁移需求、验证方式和回滚条件。

## Issue 就绪条件

每个 [Issue](../templates/issue.md) 必须小、独立、可测试、可审阅，并记录：

- 父 Work Item、唯一 Target（Workspace 或 Service）和边界；
- 新日期型 Requirement 使用父级内唯一的 `ISSUE-<YYYYMMDD>-<小写 kebab-case 业务含义>`；Bug、Incident、
  Tech Debt、Maintenance 和旧 Requirement 保留 `ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>`；
  两种格式的语义后缀都必须在当前 Target 的 Branch 命名空间内唯一；
- 新日期型 Requirement Issue 只归属一个 Milestone，并与 Milestone 清单双向一致；
- 验收标准与父级目标的对应关系；
- 依赖关系，不要求同一 Target 只能有一个 Issue；
- 测试责任、风险和完成判据。

## Development 就绪条件

进入 Development 前还必须有已审阅的 [Plan](../templates/plan.md)，覆盖技术方案、受影响模块、
API、事件或数据库变化、实现步骤、错误处理、测试、迁移、回滚、风险和完成标准。

## 结果

- 全部必需项有证据：`PASS`。
- 信息不完整但无需用户决策：`BLOCKED`，列出缺项和获得方式。
- 存在必须由用户决定的冲突：`ASK_HUMAN`，受影响流程为 `BLOCKED`。
- 不得为赶进度把缺项标成不适用；确实不适用时必须记录理由。
