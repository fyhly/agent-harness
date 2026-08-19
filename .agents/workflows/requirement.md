# 需求工作流（Requirement）

## 目的

把新需求或新能力转化为明确的业务结果、可验证验收标准，以及属于该 Requirement
的可独立规划 Issue。它不是缺陷、事故、重构或例行升级的默认入口。

## 触发条件

当请求不是活跃 [Incident](incident.md)、已有行为偏离明确预期的 [Bug](bug.md)、结构性 [Tech Debt](tech-debt.md) 或例行 [Maintenance](maintenance.md)，且主要目标是新增或改变用户/业务能力时，进入 Requirement Workflow；分类依据来自 [Intake](intake.md)。

## 输入

- 按 [Requirement 模板](../templates/requirement.md) 记录的目标、范围和上下文；
- 用户、业务和系统约束；
- 现有架构、系统知识、设计文档、ADR 和真实代码证据（在相应 Phase 可用时）；
- 已记录的 [Decision](../templates/decision.md) 或 [ADR](../templates/adr.md)。

## 流程

1. 明确用户或业务结果、目标行为、范围、非目标和成功指标。
2. 将模糊期望改写为可测试的验收标准；冲突或多义行为按
   [Human Decision](../policies/human-decision.md) 进入 `ASK_HUMAN`。
3. 基于真实证据识别受影响领域、候选服务、API、事件或数据库变化和跨服务依赖，不按仓库名猜测。
4. 将工作拆为小、独立、可测试、可审阅的
   [Issue](../templates/issue.md)，保留依赖图；同一 Service 可有多个 Issue。
5. 对每个 Issue 执行 [Planning](planning.md)，并通过
   [Definition of Ready](../policies/definition-of-ready.md)。
6. 就绪后依次进入 [Development](development.md)、[Review](review.md)，实现与交付遵循
   [Delivery Safety](../policies/delivery-safety.md)；需要交付时再进入 [Promotion](promotion.md) 和
   [Release](release.md)。
7. 按 [Definition of Done](../policies/definition-of-done.md) 汇总场景验证和父级完成证据。

## 输出

- 完整 Requirement 记录和可测试验收标准；
- 影响分析、决策、Issue 列表及依赖关系；
- 每个 Issue 的 [Plan](../templates/plan.md) 和状态；
- 业务场景验证、剩余风险和 DoD 结果。

## 推进条件

- 规划前通过 Requirement 和 Issue DoR；开发前通过 Development Ready；
- 只有 Requirement 场景和全部必需 Issue 完成后，父级 DoD 才能 `PASS`。

## 失败状态

- `BLOCKED`：缺少系统证据、依赖结果、Plan 或测试条件。
- `ASK_HUMAN`：验收标准冲突、产品行为多义或范围/架构决策超出 Agent 边界。
- `FAIL`：实现或场景验证不满足验收标准；进入 Troubleshooting 或重新规划。
- `NOT_CONFIGURED`：所需外部能力未配置；能力返回该状态，依赖阶段保持 `BLOCKED`。
