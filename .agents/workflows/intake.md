# 接入工作流（Intake）

## 目的

将用户请求唯一归类为 Requirement、Bug、Incident、Tech Debt 或 Maintenance，并为后续 Workflow
保留原始意图、证据和缺失信息。不得新增第六类，也不得默认把所有请求当 Requirement。

## 输入

- 用户原始请求和期望结果；
- 当前影响、紧急性、时间范围和已有证据；
- 已知系统、服务或 Work Item 上下文；
- 用户已确认的约束和决策。

## 触发条件

新请求或需要重新分类的请求进入 Intake；入口沿用既有根入口与 Intake 路由，不在本 Workflow 重复定义上游步骤。

## 流程

1. 原样记录目标、症状、影响和用户用语，不先改写成解决方案。
2. 若当前存在生产服务中断、降级或需立即恢复稳定性的影响，归为
   [Incident](incident.md)，使用 [Incident 模板](../templates/incident.md)。
3. 否则，若已存在行为偏离明确预期，归为 [Bug](bug.md)，使用
   [Bug 模板](../templates/bug.md)。
4. 否则，若目标是新增或改变用户/业务能力，归为 Requirement，并唯一进入
   [Requirement Delivery](requirement-delivery.md)，使用 [Requirement 模板](../templates/requirement.md)。
5. 否则，若目标是在保持约定外部行为的前提下消除结构性成本或长期工程风险，归为
   [Tech Debt](tech-debt.md)，使用 [Tech Debt 模板](../templates/tech-debt.md)。
6. 否则，若目标是依赖、Runtime、配置、证书或例行工程维护，归为
   [Maintenance](maintenance.md)，使用 [Maintenance 模板](../templates/maintenance.md)。
7. 记录选择理由、未选择相邻类型的理由和缺失字段；分类或行为是否应改变不清楚时，按
   [Human Decision](../policies/human-decision.md) 询问，再检查
   [Definition of Ready](../policies/definition-of-ready.md)。

## 输出

- 唯一 Work Item 类型和对应 Workflow；
- 对应模板、原始请求摘要、分类理由和初始证据；
- 缺失信息、DoR 结果和下一动作；
- 需要用户决定时的结构化决策请求。

## 推进条件

- 分类必须基于主要目标和当前影响，而不是拟采用的技术方案；
- 活跃 Incident 的止血优先级高于永久修复分类；后续修复仍归属于该 Incident；
- Intake 只定义分类和路由；真实 Work Item 实例必须在分类与 DoR 输入成立后，按 `work/` 模型和对应
  Template 创建，不得由 Intake 猜测内容。

## 失败状态

- `BLOCKED`：缺少足以区分五类入口的事实；列出最少缺项。
- `ASK_HUMAN`：多个合理分类会改变产品行为、紧急处置或范围。
- `FAIL`：请求被错误归为多类、归入未定义类型，或没有保存原始意图；返回 Intake 重新分类。
- `NOT_CONFIGURED`：所需外部能力未配置；能力返回该状态，依赖阶段保持 `BLOCKED`。
