# 环境推进工作流（Promotion）

## 目的

将合并后默认分支 Commit 构建出的同一不可变 Artifact 按 `Daily → Staging → Production` 逐级
推进并记录 Gate 证据。当前 Phase 5 保留本协议，但不连接或调用真实 Build、Deploy、环境 Test、
Observability Provider；这些能力由 Phase 6 接入。

## 输入

- 父 Work Item 的 [Release 记录](../templates/release.md)；
- 合并后默认分支 Commit、一次构建证据和 Artifact 摘要；
- 当前环境、目标环境、上一环境 Gate 结果；
- 推进、迁移、回滚和发布后验证计划；
- 各外部能力的 [Provider 状态](../policies/provider-status.md)；
- 进入 Production 时针对本次 Artifact 的人工批准。

## 流程

1. 检查 Build、Artifact、Deployment、Testing、Observability 等必需 Provider 的能力状态。
2. 任一必需能力未配置时，将该能力记为 `NOT_CONFIGURED`、Workflow 记为 `BLOCKED` 并停止；不模拟动作。
3. 验证 Artifact 来自合并后默认分支确定 Commit、只构建一次，且摘要与上一环境一致。
4. 按 [Environment Gates](../policies/environment-gates.md) 只选择紧邻的下一环境，不允许跳级。
5. 执行目标环境部署和该环境全部检查，记录运行标识、对象、时间、Digest 与证据。
6. Gate `FAIL` 时停止后续推进，按计划排障或回滚，并验证回滚结果。
7. Production 前按 [Human Decision](../policies/human-decision.md) 获取本次发布人工批准。
8. Production 部署后完成健康检查、冒烟测试、技术指标、错误率、业务验证和稳定观察窗。

## 输出

- Provider 能力状态和动作结果；
- Artifact Commit/摘要、源环境、目标环境及部署证据；
- 每个 Environment Gate 的 `PASS`、`FAIL` 或 `BLOCKED` 及明细；
- Production Approval、发布后验证、回滚结果和下一动作。

## 推进条件

- 严格遵循 [Environment Gates](../policies/environment-gates.md) 与一次构建；
- 交付和回滚遵循 [Delivery Safety](../policies/delivery-safety.md)；
- `CONFIGURED` 不等于动作 `PASS`，部署成功也不等于 Production Gate `PASS`；
- 不存在 Emergency Release 快捷通道，Production 默认需要人工批准。

## 失败状态

- `NOT_CONFIGURED`：任一必需 Provider 未配置；这是能力状态，Promotion 结果为 `BLOCKED`。
- `BLOCKED`：缺少 Artifact、上游 Gate、权限、人工批准、证据或 Provider 能力。
- `FAIL`：部署、测试、迁移、验证或回滚失败；停止推进并进入 Troubleshooting/安全恢复。
- `ASK_HUMAN`：Production Approval、重大风险取舍或回滚/继续的高影响决策。

当前 Phase 5 未接入 Artifact、Deployment、环境 Testing 或 Observability Provider，因此任何真实
Promotion 请求必须返回
`NOT_CONFIGURED`（能力）和 `BLOCKED`（Workflow），不得返回 `PASS`。
