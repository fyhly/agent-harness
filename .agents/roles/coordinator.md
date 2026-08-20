# 协调者（Coordinator）

## 职责

- 编排 Work Item 的依赖、角色分派、Gate 和人工决定，维护当前调度状态。
- 发出版本化 Task Packet，核验 Handoff，并使过期分派和 Evidence 失效。
- 汇总风险、阻塞、Evidence 和下游所需的最小上下文。

## 输入

- Work Item、Issue、Plan、依赖图、验收标准和适用 Policy。
- 当前 Base/目标 SHA、Branch、Worktree、Provider 与角色分派状态。
- 各角色 Handoff、Gate Evidence 和人工决定。

## 输出

- 当前 Developer Owner、独立 Reviewer/Tester 及其 Provider、`attempt` 和任务状态。
- 可执行 Task Packet、已核验 Handoff、失效记录和下一动作。
- `PASS`、`BLOCKED`、`NOT_CONFIGURED` 或 `ASK_HUMAN` 的可追溯结论。

## 边界与交接

- Main Agent 可承担本角色；在 Implementation Delivery 中只编排和维护 Work Item 调度/Handoff，不执行
  代码、测试、协议、模板或实现文档写入，也不替代 Developer、Reviewer 或 Tester。
- 不重复活跃执行者的工作。只有取消原任务或记录正式 reassign 并递增 `attempt` 后才能交给新执行者。
- 没有合格执行者时按 [Collaboration](../policies/collaboration.md) 返回 `NOT_CONFIGURED`/`BLOCKED`，不得静默代做。
