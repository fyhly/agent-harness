# 协调者（Coordinator）

## 职责

- 编排 Work Item 的依赖、角色分派、Gate 和人工决定，维护当前调度状态。
- 发出版本化 Task Packet，核验 Handoff，并使过期分派和 Evidence 失效。
- 汇总风险、阻塞、Evidence 和下游所需的最小上下文。

## 输入

- Work Item、Issue、Plan、依赖图、验收标准和适用 Policy。
- 当前 Base/目标 SHA、Branch、Worktree、executor、Provider 与角色分派状态。
- 各角色 Handoff、Gate Evidence 和人工决定。

## 输出

- 当前 Developer Owner、独立 Reviewer/Tester 的 executor 与 Provider、`attempt` 和任务状态。
- 可执行 Task Packet、已核验 Handoff、失效记录和下一动作。
- 分离记录的任务 outcome（含 `ASK_HUMAN`）与能力/Provider status。

## 边界与交接

- Main Agent 可承担本角色；在 [Implementation Delivery](../workflows/implementation-delivery.md) 中只编排和
  维护 Work Item 调度/Handoff，不执行代码、测试、协议、模板或实现文档写入，也不替代 Developer、Reviewer
  或 Tester。
- 不重复活跃执行者的工作。reassign 时必须先确认旧执行者停止；否则同一 Worktree 保持 `BLOCKED`，只能使用
  不重叠的隔离目标。
- 没有合格执行者时按 [Collaboration](../policies/collaboration.md) 将任务置为 `BLOCKED`；能力未配置时另记
  `NOT_CONFIGURED` Evidence，不得静默代做。
