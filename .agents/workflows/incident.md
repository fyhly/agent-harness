# 事故工作流（Incident）

## 目的

处理正在发生或已发生的线上故障。优先顺序固定为先止血、恢复和稳定服务，再做根因分析、永久修复
与复盘；不得把 Incident 当普通 Requirement 流程执行。

## 触发条件

线上故障正在发生或已经发生，且影响包括生产中断、降级或需要立即恢复稳定性时，优先进入本 Workflow。

## 输入

- 按 [Incident 模板](../templates/incident.md) 记录的影响、严重性、发现时间和当前状态；
- 健康检查、日志、指标、Trace、变更和用户影响等证据；
- 已执行动作、结果、负责人、沟通和时间线；
- 可用的回滚、降级、隔离或其他恢复选项。

## 流程

1. 确认影响与严重性，启动时间线并保存证据；按 [Definition of Ready](../policies/definition-of-ready.md) 以影响、
   严重性、时间线和证据建立响应输入，不因缺少完整根因延误安全止血。
2. 选择最小、可逆、可验证的止血动作；按 [Delivery Safety](../policies/delivery-safety.md) 执行安全边界，Production
   风险动作按
   [Human Decision](../policies/human-decision.md) 获得批准。
3. 验证健康检查、关键业务结果和稳定窗口；未恢复则继续单一假设的
   [Troubleshooting](troubleshooting.md) 或执行已批准回滚。
4. 服务稳定后重建事件链，确认触发因素、根因、促成因素和检测缺口。
5. 为永久修复与预防措施创建属于该 Incident 的 [Issue](../templates/issue.md)，通过
   [Planning](planning.md) 形成 [Plan](../templates/plan.md)、回归测试要求和回滚方案。
6. Issue 通过 Development Ready 后执行 [Development](development.md)，取得 `LOCAL_READY`；
   后续交付能力可用时完成 [Review](review.md) 和适用的正常 [Environment Gates](../policies/environment-gates.md)。
   不存在 Emergency Release 快捷通道。
7. 使用 [Postmortem 模板](../templates/postmortem.md) 完成复盘、行动项和长期知识沉淀，按
   [Definition of Done](../policies/definition-of-done.md) 核对 Incident 完成与复盘证据。

## 输出

- 当前影响、Incident 状态、完整时间线和恢复证据；
- 止血/回滚动作及验证结果；
- 根因、促成因素、永久修复 Issue 和预防行动项；
- Postmortem、长期知识路由和 Incident DoD 结果。

## 推进条件

- 止血动作以恢复稳定性为目标；
- 响应开始可先基于影响、严重性、时间线和证据推进，完整根因可后补；
- 服务恢复不等于 Incident 完成；
- Production 推进或变更必须通过适用环境准入和人工批准。

## 失败状态

- `BLOCKED`：缺少执行安全止血所需权限、能力、负责人或批准；立即暴露影响和恢复条件。
- `ASK_HUMAN`：Production 高风险操作、影响范围取舍或三次主要调试尝试后仍未定位。
- `FAIL`：恢复验证失败、影响扩大或回滚失败；保持 Incident 活跃并重新评估止血方案。
- `NOT_CONFIGURED`：观测、部署或其他 Provider 未配置；能力如实返回该状态，响应流程为 `BLOCKED`。
