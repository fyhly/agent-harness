# 环境门禁（Environment Gates）

## 目的

定义固定链路 `Local → Daily → Staging → Production` 的准入、验收和失败恢复条件。不得跳级，不得用
后续环境结果倒推前序 Gate，也不得把 Provider 能力或单次部署成功等同于 Gate `PASS`。

## 通用证据规则

- Local Evidence 遵循本地 DoD，不要求尚未产生的 Merge、Artifact 或 Release 字段；
- 人工决定记录批准人、Decision ID 或稳定引用、时间、范围和决定；
- Build Once 后的每项外部环境动作 Evidence 包含 Release、Commit、Artifact Digest、执行对象、环境、
  时间、Request 或 Run ID、结果和可追溯位置；
- 每项外部能力和检查先标为 `REQUIRED` 或 `NOT_APPLICABLE` 并给出 Evidence；适用性未知时 Gate
  `BLOCKED`，不得静默跳过；
- Artifact、Build、Deployment 和 Environment Testing 对真实环境推进固定为 `REQUIRED`，不得标为
  `NOT_APPLICABLE`；Metrics 对 Production 固定为 `REQUIRED`；
- Logs、Metrics、Tracing 分别判定适用性；每个 `REQUIRED` 子能力记录精确目标、查询时间窗、查询或
  Run ID 和 Evidence，任一未配置都使 Gate `BLOCKED`；
- Database Read-only 必须验证精确 endpoint、database、schema、只读身份和有界查询；拒绝写语句、
  事务副作用和未脱敏结果，无法证明只读或适用性未知时 Gate `BLOCKED`；
- Provider 能力状态与动作结果分开记录：能力 `CONFIGURED` 只允许执行，动作仍须实际返回 `PASS`；
- 每次只推进到一个紧邻目标：`Local → Daily`、`Daily → Staging`、`Staging → Production`；
- 未知、未配置、证据缺失或目标不一致均为 `BLOCKED`，不能跳过；
- Production Approval 不能由历史批准、默认设置、Agent 推断或其他 Artifact 的批准代替。

## Local 推进条件

验证适用的本地构建、代码检查、单元测试、服务集成测试和本地场景，并完成开发者自审。Issue 满足
[Definition of Done](definition-of-done.md) 的本地实现完成条件后产生 `LOCAL_READY`；此 Gate 不以
Merge 后 Artifact、PR、CI 或独立 Review 为前置。

## Build Once 与 Artifact 条件

人工 Merge 完成后，必须从默认分支确定包含批准范围的 Commit，并且：

- 记录默认分支、Commit、Merge Evidence、Build Provider、Build Run ID、时间和动作结果；
- 该 Commit 只构建一次，由 Artifact Provider 返回一个不可变 Artifact ID 与 Digest；
- Daily、Staging、Production 使用同一 Digest，任何重建均产生新的 Build Run 和推进链；
- Build、Artifact Provider 非 `CONFIGURED`，动作未 `PASS`，或 Commit/Digest 不可追溯时，Daily 及后续
  Gate 全部 `BLOCKED`。

## Daily Gate

入口要求 Local Gate、交付实现条件和 Build Once 条件通过。目标必须是 Daily，并以当前 Digest 验证：

- Deployment 动作完成且目标服务实际使用预期 Digest；
- Health；
- Contract Test；
- Cross-Service Integration Test；
- Requirement 或对应 Work Item Scenario；
- 分别标为 `REQUIRED` 的 Logs、Metrics、Tracing 和 Database Read-only 检查；标为
  `NOT_APPLICABLE` 时逐项记录理由。

全部必需动作有成功 Evidence 才可 `PASS`。

## Staging Gate

入口要求 Daily Gate `PASS` 且 Digest 未变。目标必须是 Staging，并验证：

- Deployment 动作完成且目标使用同一 Digest；
- Smoke、E2E 和 Regression；
- Compatibility；
- `REQUIRED` 的 Migration 必须记录精确目标、Provider、Request 或 Run ID、时间、动作 `PASS` 和
  Action Evidence；不适用时必须有 Evidence 的 `NOT_APPLICABLE` 判定；
- 回滚到 Staging 上一已验证 Digest 的方案可执行，并有要求范围内的验证结果；
- 分别标为 `REQUIRED` 的 Logs、Metrics、Tracing 和 Database Read-only 检查；标为
  `NOT_APPLICABLE` 时逐项记录理由。

## Production 准入条件

入口要求 Staging Gate `PASS`、Digest 未变、目标为 Production、上一份已验证 Production Digest 已知，
且回滚和发布后验证计划可执行。随后按 [Human Decision](human-decision.md) 获得人工批准；批准必须精确
绑定：

- Release ID 和默认分支 Commit；
- Artifact Digest 与目标 Production；
- 发布范围；
- 批准时间和允许的执行窗口；
- rollout 方案的稳定 ID、Revision 和内容 Digest，以及真实 Provider/endpoint、策略、批次、比例及
  暂停/继续/停止条件；
- migration 方案的稳定 ID、Revision 和内容 Digest，或有 Evidence 的 `NOT_APPLICABLE`；
- rollback 方案的稳定 ID、Revision 和内容 Digest，以及 Provider/endpoint、上一已验证 Production
  Digest、触发条件、允许动作、恢复验证、授权模式和停止/升级边界；
- 人工授权允许执行的回滚范围和停止边界。

任一方案 Revision 或内容 Digest 变化、字段缺失/不一致/过期或动作超出授权时返回 `ASK_HUMAN`，
Production Gate 为 `BLOCKED`。
金丝雀（Canary）、滚动（Rolling）或其他策略只能遵循真实平台规则；没有面向精确目标的 Provider、
endpoint、身份和命令 Evidence 时不得选择或模拟。

## Production 验证条件

Deployment 动作成功后，仍须对同一 Digest 验证：

1. Health；
2. Smoke；
3. 来自真实 Metrics 查询的 Technical Metrics；
4. 来自真实 Metrics 查询的 Error Rate；
5. Business Result；
6. Stability Window 内未触发回滚条件。

全部必需动作和观察都有当前 Evidence 后，Production Gate 才可 `PASS`。

## 失败与回滚

- 任一动作 `FAIL` 时立即停止本次和后续环境推进，并进入 [Troubleshooting](../workflows/troubleshooting.md)；
- 回滚条件未触发时记录 `NOT_TRIGGERED` Evidence，不调用 Rollback Provider，也不产生 Rollback 动作结果；
- 触发既定回滚条件时，只回滚到目标环境上一份有验证 Evidence 的 Digest，不临时重建；
- 回滚动作完成后验证 Health、Smoke、关键指标、错误率、业务恢复和必要观察窗口；
- 回滚失败、恢复未知或影响达到 Incident 条件时，创建或关联独立 Incident Work Item，并与当前 Release
  建立双向引用；
- 回滚验证成功的 Release 状态是 `ROLLED_BACK`，不是 `RELEASED`。

## Gate 状态

- `NOT_EVALUATED`：尚未执行，不代表通过。
- `PASS`：全部必需能力、动作和检查均有当前目标的成功 Evidence。
- `FAIL`：至少一项动作或检查失败；停止推进并排障或回滚。
- `BLOCKED`：缺少上游 Gate、人工批准、Artifact、Provider 能力、权限或可信 Evidence。
- `NOT_CONFIGURED`：Provider 能力状态；依赖它的 Environment Gate 结果必须为 `BLOCKED`。

## 当前 Provider 基线

当前未验证面向本 Workspace 精确服务与环境目标的 Artifact、Build、Deployment、Environment Testing、
Logs、Metrics、Tracing 和 Database Read-only Provider、endpoint、目标身份与平台动作 Evidence，所列能力均为
`NOT_CONFIGURED`。因此 Daily、Staging 和 Production Gate 均为 `BLOCKED`；动作记录
`NOT_CONFIGURED` 且不调用 Provider，不得返回 `PASS`。
