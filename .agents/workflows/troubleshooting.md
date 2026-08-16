# 排错工作流（Troubleshooting）

## 目的

用证据驱动、可复现、单一假设的循环定位根因，再在 Development Ready 后添加回归测试、
完成最小修复并分层验证。适用于任何 Workflow 失败，不允许靠随机修改或弱化验证“试到变绿”。

## 输入

- 问题描述、期望结果、实际结果和首次发现阶段；
- 最小复现、日志、测试、指标、Trace、环境和变更证据；
- 相关父 Work Item，以及 [Issue](../templates/issue.md) 和 [Plan](../templates/plan.md)
  （诊断模式可尚未建立，修复模式必须具备）；
- 已尝试动作、结果、排除项和当前调试预算。

## 流程

1. `COLLECT_EVIDENCE`：保存原始失败、环境、版本和时间，不先改代码。
2. `REPRODUCE`：建立最小、稳定的复现；不能复现时记录条件差异和证据缺口。
3. `CLASSIFY`：归入 BUILD、TEST、CODE、DEPENDENCY、CONFIG、ENVIRONMENT、DATABASE、NETWORK、
   CONCURRENCY、CI、FLAKY 或 UNKNOWN。
4. `FORM_HYPOTHESIS`：提出一个能解释现有证据、可被证伪的根因假设。
5. `VALIDATE_HYPOTHESIS`：只做能区分该假设的最小实验，记录结果和新证据。
6. 假设被否定则更新排除项并回到步骤 4；同一根因最多三次主要有效尝试。
7. `ROOT_CAUSE`：根因确认后检查 Development Ready；若 Issue/Plan 尚未就绪，则输出诊断证据并
   交给 [Planning](planning.md)，停止在诊断模式，不修改代码或测试。
8. `FIX_AND_VERIFY`：只有在 Development Ready 通过且由
   [Development](development.md) 调用时，才添加回归测试、实施最小修复，并依次验证原失败测试、
   相关测试、模块测试、集成测试和当前 Phase 完整验收。

## 输出

- 问题、复现、证据、分类和根因；
- 已排除项、尝试记录、每次假设及验证结果；
- 回归测试、修复、分层验证和剩余风险；
- 超预算时的当前假设、建议和结构化决策请求。

## 推进条件

- 代码修改前必须有证据和已验证假设；
- 诊断模式只执行步骤 1～7；修改测试或代码前必须有已批准的 Issue、Plan 和 Development Ready；
- 修复必须针对根因并遵循 [Delivery Safety](../policies/delivery-safety.md)；
- 不得删除/Skip 测试、弱化断言、吞异常或使用不合理 Timeout；
- 三次主要有效尝试后必须按 [Human Decision](../policies/human-decision.md) 停止并询问。

## 失败状态

- `BLOCKED`：缺少复现条件、证据、环境、权限或安全实验方式；列出解除条件。
- `ASK_HUMAN`：调试预算耗尽，或下一实验涉及产品、架构、成本、安全或 Production 决策。
- `FAIL`：假设被证伪或修复后分层验证失败；保留结果，预算允许时进入下一假设。
- `NOT_CONFIGURED`：日志、CI、环境或数据库等 Provider 未配置；如实记录，Workflow 为 `BLOCKED`。
