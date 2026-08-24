# 策略（Policies）

本目录定义所有 Workflow 必须遵守的推进条件、禁止事项和阻塞语义。Policy
约束 Workflow，但不负责执行具体动作。

## 策略索引

| Policy | 约束 |
| --- | --- |
| [Definition of Ready](definition-of-ready.md) | Work Item、Issue 和 Plan 何时允许进入下一阶段 |
| [Definition of Done](definition-of-done.md) | 实现、Work Item 和 Release 何时可以声明完成 |
| [Environment Gates](environment-gates.md) | Local、Daily、Staging、Production 的逐级准入条件 |
| [Provider Status](provider-status.md) | 外部能力的真实状态和证据要求 |
| [Delivery Safety](delivery-safety.md) | 分支、测试、Artifact、发布和回滚的安全底线 |
| [Human Decision](human-decision.md) | Agent 自主决策与必须询问用户的边界 |
| [Subagent Coordination](subagent-coordination.md) | Subagent 分派、隔离、结果验收和失败回收边界 |

任何实施任务在 Intake 前必须完整读取 [Human Decision](human-decision.md)；此处只保留该唯一元约束的链接，不复制正文。

## 判定规则

- `PASS`：所有必需条件都有当前、可追溯的证据。
- `FAIL`：已有证据证明至少一个必需条件不满足。
- `BLOCKED`：缺少必要输入、决策、权限、能力或上游结果，暂时不能判定或推进。
- `NOT_CONFIGURED`：外部 Provider 能力没有配置；它是能力状态，不是成功状态。
- `ASK_HUMAN`：触发必须由用户决定的事项；在决定前，受影响的推进保持 `BLOCKED`。

不得把未知、未检查、跳过或 `NOT_CONFIGURED` 解释为 `PASS`。
