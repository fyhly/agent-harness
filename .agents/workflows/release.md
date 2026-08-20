# 发布工作流（Release）

## 目的

把父 Work Item 在人工 Merge 后生成的唯一 Artifact 逐级推进，经 Production 验证和稳定观察形成可追溯
Release。Release 不是顶层对象；Merge、Build、Deploy 或 Rollback 的单项成功都不等于发布完成。

## 输入

- 使用 [Release 模板](../templates/release.md) 且归属于父 Work Item 的记录；新日期型 Requirement 仅在真实
  发布范围出现时创建 `release/<RELEASE-ID>.md`，其他四类与旧 Requirement 使用其既有分类路径；
- 父 Work Item、Issue、Plan、Review、测试和 [Definition of Done](../policies/definition-of-done.md) Evidence；
- 人工 Merge、合并后默认分支 Commit、Build Run 和不可变 Artifact Digest；
- Provider preflight、逐环境部署/测试/可观测动作和 Environment Gate Evidence；
- 每项外部能力的 `REQUIRED` 或 `NOT_APPLICABLE` 判定及 Evidence；
- rollout、迁移、发布后验证、回滚、Incident 和沟通计划；
- 精确绑定本次发布的 Production 人工批准。

## 流程

1. 验证 Release 归属于具体 Work Item；拒绝全局 `releases/` 或孤立 Release。
2. 检查全部必需 Issue 的 Implementation DoD、Review、交付 Gate 和人工 Merge Evidence，记录剩余风险。
3. 从 Merge 后默认分支确定 Commit，并验证一次 Build 的 Run 与该 Commit、Artifact ID 和不可变 Digest
   可追溯；不为 Daily、Staging 或 Production 重建。
4. Artifact、Build、Deployment、Environment Testing 和 Production Metrics 固定为 `REQUIRED`；
   Logs、Tracing、Database Read-only 及非 Production 环境的 Metrics 按范围判定为 `REQUIRED` 或
   `NOT_APPLICABLE` 并附 Evidence。未知适用性使 Release `BLOCKED`。`REQUIRED` 能力只有
   `CONFIGURED` 才可尝试动作，每次动作单独记录 `PASS`、`FAIL`、`BLOCKED` 或未调用时的
   `NOT_CONFIGURED`。
5. 调用 [Promotion](promotion.md) 协议，以同一 Digest 依次完成 Daily 和 Staging；任一 Gate 非
   `PASS` 即停止，不跳级。
6. Production 前取得绑定 Release ID、Commit、Digest、Production、范围、批准时间或有效窗口，以及
   rollout、migration、rollback 方案稳定 ID、Revision 和内容 Digest 的人工批准。rollout 方案冻结
   Provider/endpoint、策略、批次、比例及暂停/继续/停止条件；rollback 方案冻结 Provider/endpoint、
   目标 Digest、触发条件、允许动作、恢复验证、授权模式和停止/升级边界。任一方案 Revision 或内容
   Digest 变化、字段不一致/过期、缺 Evidence 或动作超出授权时 `ASK_HUMAN`，Release 保持 `BLOCKED`。
7. 仅按真实 Deployment Provider 规则执行金丝雀（Canary）、滚动（Rolling）或其他 rollout；随后验证
   Health、Smoke、技术指标、错误率、业务结果和 Stability Window。技术指标与错误率必须来自真实
   Metrics Evidence；部署成功不能替代这些验证。
8. 任一失败进入 [Troubleshooting](troubleshooting.md)，停止后续推进；触发回滚时使用目标环境上一份已
   验证 Digest，记录回滚 Run 并验证恢复；未触发时记录 `NOT_TRIGGERED` Evidence，不调用 Provider 或
   产生 Rollback 动作结果。必要时创建或关联独立 Incident Work Item，并与当前 Release 建立双向引用。
9. 只有 Production Gate 全部 `PASS` 才标记 `RELEASED`；已验证回滚标记 `ROLLED_BACK`，且明确不等于
   `RELEASED`。同步 Release、父 Work Item 和相关 Source of Truth。

## 输出

- 归属于父 Work Item 的完整 Release 记录；
- Merge Commit、Build/Artifact Evidence 以及逐环境 Provider、Run、Digest 和 Gate Evidence；
- Production Approval 绑定、rollout、发布后验证和 Stability Window Evidence；
- Troubleshooting、上一已验证 Digest、Rollback 恢复与 Incident Evidence；
- 最终 `RELEASED`、`ROLLED_BACK`、`FAIL` 或 `BLOCKED` 状态及后续动作。

## 推进条件

- Release 前满足 [Definition of Done](../policies/definition-of-done.md) 的实现和 Work Item 条件；
- Promotion 满足 [Environment Gates](../policies/environment-gates.md) 与
  [Delivery Safety](../policies/delivery-safety.md)；
- Production Approval 是不可复用的人工决策；Production 全部验证通过才可 `RELEASED`；
- Provider 能力与动作结果始终分开，未知、未配置或缺失 Evidence 不得按成功处理。

## 结果状态

- `RELEASED`：Production Gate 的全部必需动作和检查均有当前 Digest 的 `PASS` Evidence。
- `ROLLED_BACK`：已回滚到上一已验证 Digest 且恢复验证通过；明确不等于 `RELEASED`。
- `FAIL`：环境动作或验证失败，且尚未验证恢复到安全状态。
- `BLOCKED`：适用性、Provider、Artifact、上游 Gate、批准、权限或可信 Evidence 缺失。

`ASK_HUMAN` 是决策请求，不是 Release 最终状态；等待决定期间最终状态保持 `BLOCKED`。

## 当前 Provider 基线

当前未验证面向本 Workspace 精确服务与环境目标的 Artifact、Build、Deployment、Environment Testing、
Logs、Metrics、Tracing 和 Database Read-only Provider、endpoint、目标身份与平台动作 Evidence，所列能力均为
`NOT_CONFIGURED`，Release 为 `BLOCKED`。当前动作记录 `NOT_CONFIGURED` 且不调用 Provider；待精确目标
条件确认后重新 preflight。
