# 缺陷工作流（Bug）

## 目的

用可验证证据修复“现有行为偏离明确预期”的普通缺陷。核心链路是证据 → 复现 → 根因 →
回归测试 → 修复，而不是猜测后直接改代码。

## 触发条件

当问题不是需要立即止血的活跃 [Incident](incident.md)，且已确认现有行为偏离明确预期时，进入本 Bug
Workflow；分类依据来自 [Intake](intake.md)。

## 输入

- 按 [Bug 模板](../templates/bug.md) 记录的预期行为与实际行为；
- 影响范围、严重性、复现步骤、日志、测试结果和环境信息；
- 引入问题的变更或相关代码证据（若已知）；
- 已有的 [Issue](../templates/issue.md) 和 [Plan](../templates/plan.md)（若尚未创建，则在根因确认后补建）。

## 流程

1. 确认该问题不是需要立即止血的活跃 Incident；若是，转入 [Incident](incident.md)。
2. 保存原始证据，在最小可信环境复现；不能复现时记录已验证条件，不猜根因。
3. 以诊断模式执行 [Troubleshooting](troubleshooting.md) 的证据、复现、分类和假设验证步骤，
   定位根因后停止；此时不修改代码或测试。
4. 为已确认根因创建或更新属于该 Bug 的 [Issue](../templates/issue.md)，通过
   [Planning](planning.md) 补全 [Plan](../templates/plan.md)、回归测试和回滚要求。
5. Issue 通过 Development Ready 后进入 [Development](development.md)：进入前 Issue 与 Plan 必须通过
   [Definition of Ready](../policies/definition-of-ready.md)，实现受 [Delivery Safety](../policies/delivery-safety.md)
   约束；先添加能暴露同一根因的回归测试，再做最小根因修复，不混入无关重构。
6. 分层运行原失败测试、相关测试、模块测试、适用集成测试和场景验证，取得 `LOCAL_READY` 证据。
7. 在后续交付能力可用时执行 [Review](review.md)，更新 Bug 证据和相关 Source of Truth；完成证据按
   [Definition of Done](../policies/definition-of-done.md) 判定。

## 输出

- 可复现证据或明确的不可复现报告；
- 已验证根因和排除项；
- 回归测试、最小修复和分层验证结果；
- Review 结论、剩余风险和 Bug DoD 结果。

## 推进条件

- 修复前必须有复现或足以证明根因的等价证据；
- 实现与测试安全边界遵循 [Delivery Safety](../policies/delivery-safety.md)。

## 失败状态

- `BLOCKED`：无法取得复现所需数据、环境或依赖，且当前证据不足以安全修复。
- `ASK_HUMAN`：预期行为本身不明确、修复需要范围/公共接口/数据模型决策，或调试预算耗尽。
- `FAIL`：回归测试或分层验证失败；返回 Troubleshooting，不声明修复完成。
- `NOT_CONFIGURED`：外部日志、CI 或环境能力未配置；记录能力状态，Workflow 保持 `BLOCKED`。
