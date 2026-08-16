# 环境推进工作流（Promotion）

## 目的

在人工完成 Merge 后，从默认分支的确定 Commit 只构建一次不可变 Artifact，并将同一 Digest 按
`Daily → Staging → Production` 相邻推进。能力状态、每次动作结果和 Environment Gate 分开记录；
任何必需 Provider 未配置、动作失败或证据不完整时停止，不推断成功。

## 输入

- 父 Work Item 中使用 [Release 模板](../templates/release.md) 的 Release 记录；
- 人工 Merge 证据、默认分支名称及合并后从默认分支确定的 Commit；
- Build Once、部署、测试、可观测、迁移、发布后验证和回滚计划；
- 各外部能力的 [Provider 状态](../policies/provider-status.md)；
- 每项外部能力的 `REQUIRED` 或 `NOT_APPLICABLE` 判定及 Evidence；
- 目标环境上一份已验证 Artifact Digest 及其证据；
- 进入 Production 时精确绑定本次发布的人工批准。

## 流程

1. Artifact、Build、Deployment 和 Environment Testing 对真实推进固定为 `REQUIRED`，Metrics 对
   Production 固定为 `REQUIRED`；Logs、Tracing、Database Read-only 及非 Production 环境的 Metrics
   按本次范围判定为 `REQUIRED` 或 `NOT_APPLICABLE` 并附 Evidence。适用性未知时 Promotion 为
   `BLOCKED`。只对 `REQUIRED` 能力做 Provider preflight；能力不是 `CONFIGURED` 时记录能力状态和
   动作 `NOT_CONFIGURED` 或 `BLOCKED`，停止且不调用 Provider。
2. 验证 Merge 由人工完成，并从默认分支确定一个包含本次批准范围的 Commit；记录默认分支、Commit、
   Release 与 Merge Evidence，不由 Agent 执行或推断 Merge。
3. 对该 Commit 只调用一次已配置的 Build 能力，记录 Build Provider、Run ID、时间和动作结果；成功后由
   Artifact 能力返回不可变 Digest 及可追溯证据。Build 或 Artifact 动作未实际 `PASS` 时停止。
4. 使用同一 Digest 按 [Environment Gates](../policies/environment-gates.md) 执行相邻推进：先 Daily，
   Daily `PASS` 后才可 Staging，Staging `PASS` 后才可申请 Production；任何重建都开始新的推进链。
5. 每个环境分别记录所有 `REQUIRED` 的 Deployment、Environment Testing、Logs、Metrics、Tracing 和
   Database Read-only 动作。Logs、Metrics、Tracing 各自记录精确目标、时间窗、查询或 Run ID、结果和
   Evidence；Database Read-only 先验证精确 endpoint、database、schema、只读身份与有界查询，拒绝写
   语句、事务副作用和未脱敏结果。`NOT_APPLICABLE` 必须有理由，无法证明只读时 `BLOCKED`。
6. Production 前取得人工批准。批准必须精确绑定 Release ID、默认分支 Commit、Artifact Digest、
   Production、发布范围、批准时间或有效执行窗口，以及带稳定 ID、Revision 和内容 Digest 的 rollout、
   migration 和 rollback 方案；rollout 方案冻结 Provider/endpoint、策略、批次、比例及暂停/继续/停止
   条件，rollback 方案冻结 Provider/endpoint、目标 Digest、触发条件、允许动作、恢复验证、授权模式和
   停止/升级边界。任一方案 Revision 或内容 Digest 变化、字段缺少/不一致/过期或动作超出授权时，立即
   `ASK_HUMAN` 且 Workflow `BLOCKED`；历史批准不得复用。
7. 金丝雀（Canary）、滚动（Rolling）或其他 rollout 方式只按已配置 Deployment Provider 的真实平台
   规则和可验证命令执行；未确认精确目标、endpoint、身份和平台规则时不选择、不模拟策略。
8. Production 部署动作成功后仍须依次验证 Health、Smoke、技术指标、错误率、业务结果和 Stability
   Window；技术指标和错误率必须来自真实 Metrics 查询 Evidence。全部动作有当前 Digest 的成功证据后，
   Production Gate 才可 `PASS`。
9. 任一部署或验证动作 `FAIL` 时停止后续推进，进入 [Troubleshooting](troubleshooting.md)；满足既定
   回滚条件时回滚到目标环境上一份已验证 Digest，并验证 Health、Smoke、关键指标、错误率和业务恢复。
   条件未触发时记录 `NOT_TRIGGERED` Evidence，不调用 Rollback Provider 或产生 Rollback 动作结果。
10. 回滚失败、恢复无法确认或影响达到 Incident 条件时，创建或关联独立 Incident Work Item，并与当前
    Release 建立双向引用。回滚成功记为 `ROLLED_BACK`，不得记为 `RELEASED`。

## 输出

- 人工 Merge、默认分支 Commit、Build Run、Artifact ID/Digest 及不可变性 Evidence；
- 每项 Provider 能力的适用性与状态，以及每次构建、制品、部署、测试、Logs、Metrics、Tracing 和
  Database Read-only 动作结果；
- Daily、Staging、Production 的源/目标、Digest、Run ID、Gate 状态和 Evidence；
- Production Approval 绑定、rollout 规则、发布后验证、Troubleshooting、Rollback 与 Incident Evidence；
- 最终 `RELEASED`、`ROLLED_BACK`、`FAIL` 或 `BLOCKED` 状态和恢复条件。

## 推进条件

- 严格遵循相邻环境顺序和 Build Once，同一推进链的 Artifact Digest 不变；
- 交付和回滚遵循 [Delivery Safety](../policies/delivery-safety.md)；
- `CONFIGURED` 只允许尝试动作；动作和 Gate 必须各自有当前目标的 `PASS` Evidence；
- 不存在 Emergency Release 快捷通道，Production 默认需要人工批准；
- 未验证真实 Provider 之前不创建 Provider 专用适配器。

## 结果状态

- `BLOCKED`：适用性、Artifact、上游 Gate、Provider 能力、权限、人工批准或 Evidence 缺失。
- `FAIL`：部署、测试、迁移、验证或回滚失败；停止推进并排障或安全恢复。
- `ROLLED_BACK`：已回滚到上一已验证 Digest 且恢复验证通过；不等于 `RELEASED`。
- `RELEASED`：仅 Production Gate 全部 `PASS` 后成立。
- `ASK_HUMAN`：需要 Production Approval 或动作超出已批准的发布/回滚授权；Workflow 保持 `BLOCKED`。

## 当前 Provider 基线

当前未验证面向本 Workspace 精确服务与环境目标的 Artifact、Build、Deployment、Environment Testing、
Logs、Metrics、Tracing 和 Database Read-only Provider、endpoint、目标身份与平台动作 Evidence，所列能力均为
`NOT_CONFIGURED`。因此任何真实 Promotion 请求必须记录动作 `NOT_CONFIGURED`、Workflow `BLOCKED`；
不得调用 Provider 或返回 Gate `PASS`。
