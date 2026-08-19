# 维护工作流（Maintenance）

## 目的

处理依赖、Runtime、配置、证书和例行工程维护，使受维护对象从明确当前状态安全迁移到明确目标状态。
它不承载未声明的产品行为变化或纯结构性重构。

## 触发条件

依赖、Runtime、配置、证书或例行工程维护请求，且保持约定外部行为时进入本 Workflow；需要改变业务行为转
Requirement，已有活跃线上影响转 Incident。

## 输入

- 按 [Maintenance 模板](../templates/maintenance.md) 记录的对象、当前状态和目标状态；
- 升级/维护驱动因素、截止时间、支持策略和来源证据；
- 兼容性、迁移、数据/配置影响、安全公告和回滚约束；
- 父 Work Item 下的 [Issue](../templates/issue.md) 及测试基线。

## 流程

1. 验证当前版本/配置与目标版本/配置，记录事实来源，不根据名称猜测。
2. 识别兼容性、弃用项、迁移步骤、停机风险、数据影响和回滚边界。
3. 若维护会改变用户/业务行为，转入 Requirement；若已造成活跃线上影响，转入 Incident。
4. 将维护拆为可独立验证的 Issue，并通过 [Planning](planning.md) 形成
   [Plan](../templates/plan.md) 与分阶段回滚点；按 [Definition of Ready](../policies/definition-of-ready.md) 确认规划准入。
5. 在隔离环境执行 [Development](development.md)，按 [Delivery Safety](../policies/delivery-safety.md) 先验证兼容性和
   迁移，再更新受影响对象。
6. 运行构建、单元测试、集成测试、兼容性、迁移和回滚等适用验证。
7. 执行 [Review](review.md)，更新版本/配置事实、运行手册和剩余风险。

## 输出

- 经过证据确认的当前/目标状态和变更原因；
- 兼容性分析、Issue、Plan、迁移与回滚方案；
- 修改、测试、迁移/回滚验证和 Review 结果；
- 更新后的 Source of Truth 和 Maintenance DoD 结果。

## 推进条件

- 规划和开发分别满足对应准入条件；
- 供应商文档或版本信息必须可追溯，未知兼容性不能默认为兼容；
- 数据、配置和交付安全满足适用安全边界；
- 目标状态、兼容性、迁移与回滚均有证据后，Maintenance DoD 才可 `PASS`。

## 失败状态

- `BLOCKED`：目标版本、支持策略、兼容性证据、迁移条件或回滚能力缺失。
- `ASK_HUMAN`：维护引入破坏性变更、停机、重大成本/安全风险或改变产品行为。
- `FAIL`：兼容性、迁移、回滚或分层测试失败；恢复到已知状态并进入 Troubleshooting。
- `NOT_CONFIGURED`：制品、测试、环境或其他 Provider 未配置；能力返回该状态，Workflow 为 `BLOCKED`。
