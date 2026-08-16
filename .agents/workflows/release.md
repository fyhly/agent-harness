# 发布工作流（Release）

## 目的

把已完成实现的父 Work Item 通过环境推进、Production 验证和稳定性观察形成可追溯 Release 结果。
Release 不是顶层对象，也不能把 Merge 或 Deploy 成功等同于发布完成。

## 输入

- 位于 `work/<type>/<id>/release/`、使用 [Release 模板](../templates/release.md) 的记录；
- 父 Work Item、Issue、Plan、Review、测试和 [Definition of Done](../policies/definition-of-done.md) 证据；
- 合并后默认分支 Commit、一次构建记录和不可变 Artifact 摘要；
- 推进、迁移、回滚、发布后验证和沟通计划；
- Environment Gate、Provider 状态和 Production 人工批准。

## 流程

1. 验证 Release 归属于具体 Work Item；拒绝全局 `releases/` 或孤立 Release。
2. 检查全部必需 Issue 的 Implementation DoD、Review 和适用交付 Gate，记录剩余风险。
3. 验证一次构建的 Commit、Artifact 摘要和可追溯证据，不为不同环境重新构建。
4. 调用 [Promotion](promotion.md) 协议逐级完成 Daily、Staging 和 Production；任一阻塞或失败即停止。
5. Production 前获得本次 Artifact/范围的人工批准，不复用历史批准。
6. 部署后验证健康检查、冒烟测试、技术指标、错误率、业务结果和稳定观察窗。
7. 触发回滚条件时执行已批准回滚并验证恢复；记录结果，不把回滚发布标为成功。
8. 更新 Release 记录、父 Work Item 和相关 Source of Truth；全部 Release DoD 有证据后才标记完成。

## 输出

- 归属于父 Work Item 的完整 Release 记录；
- Commit、Artifact 摘要、逐环境 Gate 与 Provider 证据；
- Production Approval、验证窗口、业务结果和稳定性证据；
- 最终 `RELEASED`、`ROLLED_BACK`、`FAIL` 或 `BLOCKED` 状态及后续动作。

## 推进条件

- Release 前满足 [Definition of Done](../policies/definition-of-done.md) 的实现和 Work Item 条件；
- Promotion 必须满足 [Environment Gates](../policies/environment-gates.md) 和
  [Delivery Safety](../policies/delivery-safety.md)；
- Production Approval 是强制人工决策；部署后全部验证通过才可 `RELEASED`；
- 未配置 Provider 按 [Provider 状态](../policies/provider-status.md) 处理，不允许跳过 Gate。

## 失败状态

- `NOT_CONFIGURED`：必需 Git/CI/Artifact/Deploy/Observability Provider 未配置；Release 为 `BLOCKED`。
- `BLOCKED`：DoD、Review、Artifact、上游 Gate、批准、权限或证据缺失。
- `FAIL`：任何环境 Gate 或发布后验证失败，且尚未恢复到安全状态。
- `ROLLED_BACK`：已完成并验证回滚；Release 未成功，需记录后续修复或重新发布条件。
- `ASK_HUMAN`：Production Approval 或继续、暂停、回滚的重大风险决策。

当前 Phase 5 不执行真实 Release，也不配置 Artifact、Deployment、Observability 或 Production
Provider；这些能力由 Phase 6 接入。需要真实外部动作时必须返回 `NOT_CONFIGURED`（能力）和
`BLOCKED`（Workflow），不得返回 `RELEASED` 或 `PASS`。
