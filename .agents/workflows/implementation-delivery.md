# 实施交付工作流（Implementation Delivery）

## 目的

把已通过 Development Ready 的 Issue 从隔离实现推进到可合并，并在存在真实发布范围时以同一不可变
Artifact 完成 Production 验证。本文只编排既有 Workflow、Policy、Role 和 Skill，不重复它们的执行契约。

## 编排边界

- Main Agent 只承担 [Coordinator](../roles/coordinator.md)：验证依赖、分派角色、核验 Handoff、检查 Gate
  和请求人工决定；不得写入代码、测试、协议、模板或实现所需文档。
- Developer、Reviewer、Tester 必须是相互独立的执行实例；同一 Issue 同一时刻只有一个 Developer Owner。
  分派与交接遵循 [Collaboration](../policies/collaboration.md)。
- Agent Teams 是可选执行方式，不是前置条件。不可用时可使用满足相同 Task Packet、隔离和独立性要求的普通
  Subagent 或人工执行者；没有合格执行者时为 `BLOCKED`，Coordinator 不得代做。
- Role、Provider 能力状态与动作结果分开记录。能力 `NOT_CONFIGURED` 表示必要配置缺失或尚未验证；依赖动作
  不得调用，其动作结果记录 `NOT_CONFIGURED`，依赖 Gate 为 `BLOCKED`。能力已配置但因权限、网络、目标或
  执行者不可用时同样为 `BLOCKED`。状态遵循 [Provider Status](../policies/provider-status.md)，不得降级为虚假
  `PASS`。

## 输入

- 父 Work Item、Issue、已确认 Plan、验收标准、适用完成定义、依赖和风险；
- 精确 Base SHA、Branch、Issue Worktree、允许文件和当前 `attempt`；
- Developer、Reviewer、Tester 的独立执行者与 Provider 状态；
- Git、PR、CI、测试及适用发布能力的当前目标和 Evidence；
- 是否存在真实运行时发布范围及其可验证依据。

## 固定流程

```text
Coordinator 分派 Developer
→ Development
→ Developer Local Verify + Self Review
→ LOCAL_READY
→ 非 amend Commit，固定精确 SHA
→ Independent Review（同一 SHA）
→ APPROVED
→ 非 Force Push 同一 SHA
→ 唯一 Draft PR
→ 当前 PR Head SHA 的 required CI
→ 独立 Tester Formal Testing（同一 SHA）
→ READY_TO_MERGE
→ ASK_HUMAN：明确 Merge 决定
→ 人工 Merge，并从默认分支验证 Commit
├─ [无真实发布范围] 适用 DoD PASS → Issue 交付实现完成 → 父 Work Item 完成条件 PASS 时标记 DONE
└─ [有真实发布范围] Build Once → 同一 Digest → Daily → Staging
   → ASK_HUMAN：绑定本次 Release/Commit/Digest/范围/窗口/方案的 Production Approval
   → Production 部署 → 验证 → 稳定观察窗
   → RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

### 1. 实现与本地冻结

1. Coordinator 核验 Development Ready 和依赖，为 Developer 发出版本化 Task Packet。
2. Developer 按 [Development](development.md) 在唯一 Issue Worktree 内实现、测试、本地验证和 Self Review；
   通过适用 DoD 后输出 `LOCAL_READY`。
3. Developer 精确暂存，并通过 [Git Delivery](../skills/git-delivery/SKILL.md) 创建非 amend 本地 Commit；以完整
   SHA 冻结 Review 输入。Commit 前的工作区内容或分支名不能替代该 SHA。

### 2. Review、远端 Gate 与 Formal Testing

1. Coordinator 将完整 diff、Plan、本地 Evidence、风险、`attempt` 和精确 SHA 分派给独立 Reviewer。
2. Reviewer 按 [Review](review.md) 返回 `APPROVED | CHANGES_REQUESTED | BLOCKED`，不直接修改变更。
3. 只有当前 SHA `APPROVED` 后，Coordinator 才调用 Git Delivery `authorize-review`，提交安全非空 Reviewer
   identity、reviewed SHA、正整数 attempt 和非空 Evidence。Git Delivery 在已验证 Git common-dir 下按完整 Work
   Item/Issue/attempt/SHA 推导 local-only direct authority ref，把严格 canonical UTF-8 JSON 写为 Git blob，并以
   create-if-absent CAS 绑定 ref；不接受 caller-supplied ref/path。只读 `inspect` 可先做 Remote preflight，但 `push`
   必须在自身任何 Remote 读写前读取并验证显式 SHA/attempt 的 exact ref/blob，Developer 才能非 Force Push 同一 SHA。ref/blob 至少保留到 Push
   完成且默认 append-only；attempt 仅为同一 SHA 上等价 `APPROVED` 记录的审计选择器，只有新 Commit/SHA 使旧授权失效；Issue Markdown 仅作非权威投影，不得授权 Push。随后创建或复用唯一 Draft PR，验证 local、remote 与 PR Head SHA 一致，并
   取得该 SHA 的 required CI Evidence。
4. required CI `PASS` 后，Coordinator 按 [Testing](testing.md) 把同一 SHA 分派给独立 Tester 执行 Formal
   Testing。Review、CI、Formal Testing 全部对当前 SHA 有效且无阻塞项时，才输出 `READY_TO_MERGE`。
5. `READY_TO_MERGE` 不授权 Merge。Coordinator 必须返回 `ASK_HUMAN`；只有本次明确人工决定后才由人工
   Merge，并从默认分支重新验证实际 Commit。

### 3. 版本失效与修复循环

任何实现变化都必须生成新 Commit，且立即使旧 SHA 的 Review、CI 和 Testing Evidence 失效：

```text
Developer Fix → Local Verify → Self Review → New Commit SHA
→ Independent Review → Push → Draft PR Head 校验 → required CI → Formal Testing
```

旧分派 `attempt`、迟到 Handoff、旧 SHA 或旧 Digest 只能保留为历史 Evidence，不得推进当前 Gate；同一 SHA
上的多个 `APPROVED` Review attempt 则是等价审计记录。Review
`CHANGES_REQUESTED`、CI/Test `FAIL` 返回 Developer；根因不明时进入 Troubleshooting。输入、范围或方案变化时
停止并重新 Planning 或请求人工决定。

### 4. Merge 后发布路径

存在真实运行时发布范围时，按 [Promotion](promotion.md) 和 [Release](release.md) 执行：

1. 从人工 Merge 后的默认分支 Commit 只构建一次，取得不可变 Artifact Digest；任何重建都开始新推进链。
2. 同一 Digest 只按 `Daily → Staging → Production` 相邻推进；每级均须有当前目标的部署、测试和适用
   Observability Evidence。
3. Production 必须在 Staging `PASS` 后取得本次人工批准；批准精确绑定 Release、Commit、Digest、环境、
   范围、窗口及 rollout/migration/rollback 方案，不能复用历史批准。
4. 部署动作成功不等于发布成功；Health、Smoke、技术指标、错误率、业务结果和稳定观察窗全部通过后才可
   `RELEASED`。已验证回滚为 `ROLLED_BACK`，不得记为成功发布。

若本次变更经 Evidence 确认没有运行时发布范围，则 Build、Artifact、Promotion 和 Release 为
`NOT_APPLICABLE`：按 [Definition of Done](../policies/definition-of-done.md) 结算其余适用条件。适用 DoD
`PASS` 后记录 Issue 交付实现完成；只有父 Work Item 的全部完成条件也有 `PASS` Evidence 时，才将其状态标记
为 `DONE`。此分支不创建 Release 记录、占位 Artifact 或虚假部署 Evidence，终态不得输出 `RELEASED`。

## 输出与状态

Coordinator 汇总 Task Packet/Handoff、当前 SHA、Review、Push/PR、CI、Testing、人工决定及适用的
Commit/Digest/环境 Evidence，并输出一个有边界的下一动作：

- `LOCAL_READY`：本地实现完成，尚未表示远端交付完成；
- `READY_TO_MERGE`：当前 SHA 的 Review、PR、required CI 和 Formal Testing Gate 通过，仍等待人工 Merge；
- `ASK_HUMAN`：需要 Merge、Production Approval 或其他强制人工决定，受影响流程保持 `BLOCKED`；
- `BLOCKED`：执行者、Provider、权限、依赖、版本绑定、决策或可信 Evidence 缺失；
- `FAIL`：已执行验证或动作失败，停止推进并进入修复/排障；
- Issue 交付实现完成 / Work Item `DONE`：仅适用于无真实发布范围且各自适用 DoD 已有 `PASS` Evidence；
- `RELEASED | ROLLED_BACK`：仅适用于存在真实发布范围且 Release Workflow 达到对应终态。
