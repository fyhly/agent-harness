# 技术债工作流（Tech Debt）

## 目的

以可衡量方式减少结构性复杂度、长期维护成本或工程风险，同时保持已约定的外部行为。若目标本身是
改变用户/业务行为，应转为 Requirement。

## 触发条件

请求主要目标是在保持约定外部行为的前提下减少结构性复杂度、长期维护成本或工程风险，并能给出可衡量指标时
进入本 Workflow；若需要改变行为则转为 Requirement。

## 输入

- 按 [Tech Debt 模板](../templates/tech-debt.md) 记录的债务证据、成本和风险；
- 必须保持的行为、边界和现有测试；
- 目标指标，例如复杂度、重复、构建时间、可靠性或可维护性；
- 父 Work Item 下的 [Issue](../templates/issue.md) 和相关架构证据。

## 流程

1. 说明当前债务的真实证据、成本和“不处理”的后果，不以抽象整洁偏好立项。
2. 固定需保持的外部行为、非目标和可量化改善目标；若外部行为发生变化，或涉及公共接口、服务边界、核心模型或
   范围变化，按 [Human Decision](../policies/human-decision.md) 停止并决策。
3. 建立特征测试或回归测试，覆盖重构前的约定行为。
4. 将债务拆为可独立回滚和审阅的 Issue，使用 [Planning](planning.md) 明确增量方案；按
   [Definition of Ready](../policies/definition-of-ready.md) 检查债务拆分和 Planning 准入。
5. 按最小增量执行 [Development](development.md)，每步保持测试通过并遵循
   [Delivery Safety](../policies/delivery-safety.md)，避免顺带新增框架或灵活性。
6. 对比基线与目标指标，执行 [Review](review.md) 和相关集成验证；按
   [Delivery Safety](../policies/delivery-safety.md) 核对 Review 与集成验证。
7. 更新 Source of Truth，记录未解决债务和明确触发条件，不把延期项伪装为完成。

## 输出

- 债务基线、保持行为和目标指标；
- Issue、[Plan](../templates/plan.md)、特征测试或回归测试；
- 增量修改、验证和指标对比；
- 剩余债务、风险和 Tech Debt DoD 结果。

## 推进条件

- 必须满足 Tech Debt 条目的准入条件；
- 外部行为改变、公共接口变化或范围扩张先停止并取得决定；
- 测试与 Review 遵循适用交付安全边界；
- 只有改善目标有证据且保持行为未回归时，DoD 才可 `PASS`。

## 失败状态

- `BLOCKED`：没有可信基线、保持行为或衡量方式，无法证明改动是改善。
- `ASK_HUMAN`：债务处理需要改变外部行为、服务边界、核心模型或关键基础设施。
- `FAIL`：指标未改善或约定行为回归；回滚受影响增量并进入 Troubleshooting/重新规划。
- `NOT_CONFIGURED`：所需测试或测量 Provider 未配置；记录状态，验证保持 `BLOCKED`。
