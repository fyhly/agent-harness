# 协作契约（Collaboration）

## 适用范围

本 Policy 约束人工与 Agent 在同一 Work Item 中的角色分派、实现交付、交接和重新分配。具体 Workflow
决定阶段顺序；本 Policy 不绑定任何 Provider，也不授权绕过其他 Policy 或 Gate。

## 角色、Provider 与责任

- Role 定义职责、输入、输出和独立性；Provider 只是承载该 Role 的执行能力。两者必须分别记录，不得建立
  固定映射，也不得把 Provider 可用解释为角色已就绪。
- Work Item Owner 对范围、优先级和人工决定负责；Architect 对架构边界和已批准设计负责。两者只有在收到
  有效 Developer 分派后才可实施写入。
- Main Agent 可承担 Coordinator。在 [Implementation Delivery](../workflows/implementation-delivery.md) 中，
  Main Agent/Coordinator 只编排、检查 Gate、维护 Work Item 调度状态和汇总 Handoff；不得执行任何实现
  写入，也不得替代 Developer、Reviewer 或 Tester。实现写入包括代码、测试、协议、模板和实现所需文档。
- 一个 Issue 同一时刻只能有一个 Developer Owner。Developer、Reviewer 和 Tester 必须使用相互独立的
  执行实例；任一角色不得批准或正式测试自己编写、实质修改的变更。

## 分派与 Task Packet

开始工作前，Coordinator 必须确认依赖已满足，并向执行者发出绑定当前分派版本的 Task Packet。至少记录：

```yaml
issue: <Issue ID>
role: <Role>
executor: <人工或 Agent 执行实例>
provider: <承载能力的 Provider；人工直接执行时 NONE>
depends_on: [<上游 Issue 及其已验证版本>]
base_sha: <40 位 Commit SHA>
branch: <精确 Branch>
worktree: <精确 Worktree>
allowed_files: [<允许写入的文件或范围>]
attempt: <单调递增的分派版本>
done_when: <输出与停止条件>
```

- `executor` 记录实际 assignee，`provider` 只记录承载能力的 Provider；人工执行者不是 Provider，直接执行
  时 `provider` 为 `NONE`。
- `depends_on`、Base SHA、Branch、Worktree、允许文件或 `attempt` 缺失、冲突或已过期时不得开始写入，任务为
  `BLOCKED`。
- 只读 Reviewer/Tester 也必须收到精确目标 SHA、`attempt` 和 Evidence 范围；Task Packet 不提供预期结论。
- 并行任务只能写入不重叠目标或独立 Worktree。Coordinator 不重复执行活跃任务，也不向第二个 Developer
  分派同一 Issue。

## Handoff

执行者结束、受阻或需要换人时必须返回可验证 Handoff，至少包含：

```yaml
issue: <Issue ID>
role: <Role>
attempt: <分派版本>
base_sha: <起始 SHA>
target_sha: <结果绑定 SHA 或 NONE>
outcome: PASS | FAIL | APPROVED | CHANGES_REQUESTED | BLOCKED | ASK_HUMAN
capabilities:
  - capability: <能力>
    provider: <Provider 或 NONE>
    status: CONFIGURED | NOT_CONFIGURED | BLOCKED
    evidence: <能力状态 Evidence>
changed_files: [<实际变更>]
evidence: [<命令、测试、Review 或任务 Evidence>]
risks: [<已知风险>]
blockers: [<阻塞及所需动作>]
next: <下游角色或下一动作>
```

`outcome` 只表达任务结果；`capabilities[].status` 分别表达能力/Provider 状态。必需能力
`NOT_CONFIGURED` 时，任务 `outcome` 必须为 `BLOCKED`，并保留该能力的 `NOT_CONFIGURED` Evidence。
需要人工决定时用 `outcome: ASK_HUMAN` 无损表达，受影响推进仍保持 `BLOCKED`。

Coordinator 必须核对实际文件、Git/Provider 状态和 Evidence 后才能接受 Handoff。状态消息、完成声明或
Handoff 本身都不能替代这些证据。

## 版本绑定与失效

- Task Packet 和 Handoff 的 `attempt` 只标识可被 reassign、取消或取代的任务分派尝试；迟到或旧 attempt
  是 superseded/historical assignment Evidence，不得覆盖当前负责人或调度状态。
- Independent Review 对精确 SHA 形成的 immutable `APPROVED` authorization 是版本绑定的审计记录，不是
  “当前分派 attempt”状态；同一 SHA 后续产生的其他 audit/review attempt 不撤销、覆盖或按 latest 选择既有批准。
- 上游依赖版本、Base SHA、目标 SHA、允许范围或已确认方案变化时，受影响的下游 Task Packet 与 Evidence
  立即失效，必须重新分派或重新执行适用 Gate。
- 只有新 Commit/SHA 使旧 Review authorization 失效；CI 和 Test Evidence 仍按各自精确 SHA/Artifact 绑定。
  不得用 `latest` 选择 Review authorization，也不得把同 SHA 的后续非批准审计尝试解释为撤销既有 immutable APPROVED 记录。

## 消息与长期事实

消息、Mailbox 和状态通知只用于协调，应包含 Issue、Role、`attempt` 和目标 SHA（适用时）。长期事实必须
写入其正式来源：范围和状态写入 Work Item，设计决定写入 Decision/ADR，变更写入 Git，测试、Review、CI
和 Provider 结果写入对应 Evidence。消息送达不代表 Handoff 已接受，也不得用聊天记录覆盖当前 Evidence。

## 取消、失联与重新分配

- 现任执行者活跃时，Coordinator 不得直接接管或重复其工作。正式 reassign 必须先请求取消原任务、使旧
  `attempt` 失效，再递增 `attempt` 并发出新 Task Packet。
- 只有确认旧执行者已经停止后，新执行者才能复用同一 Worktree。无法确认时，该 Worktree 的接管保持
  `BLOCKED`；如需继续，只能分派到不重叠的隔离目标或独立 Worktree，并在新 Task Packet 中明确边界。
- 换人不授权 Coordinator 实施写入；旧 `attempt` 失效，旧执行者不得继续写入或提交结果。

## 无执行者

必需 Provider 未配置时，能力状态为 `NOT_CONFIGURED`，依赖该角色的任务状态为 `BLOCKED`。Provider 已配置
但没有满足独立性、权限或范围要求的执行者时，任务同样为 `BLOCKED`。Main Agent/Coordinator 不得静默代做
或把自审、自测解释为独立交付。
