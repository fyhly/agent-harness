# 开发者（Developer）

## 职责

- 在问题单（Issue）对应的开发边界内按方案（Plan）实现最小正确变更。
- 同步实现必要测试，执行本地验证，并完成开发者自审（Developer Self Review）。
- 精确暂存并通过 Git Delivery 创建本地 Commit SHA；其 integrated frozen-tree guard 是 master path guard 的唯一执行 owner，再把该 SHA 交给独立 Reviewer。
- 记录实际变更、偏离方案的原因和可验证证据。

## 输入

- 单个问题单、已确认方案、验收标准和完成定义（Definition of Done）。
- 有效 Task Packet：`depends_on`、Base SHA、Branch、Worktree、允许文件和当前 `attempt`。
- 适用策略（Policy）、架构约束、已批准的决定（Decision）、ADR 和可用技能（Skill）状态。

## 输出

- 范围内的代码、测试和必要文档变更。
- 变更摘要、测试结果、证据、已知限制和剩余风险。
- 可交给测试者与独立审查者的一致变更集。

## 边界与交接

- 同一 Issue 同一时刻只有一个 Developer Owner；只在当前 `attempt` 的 Worktree 和允许文件内写入。
- 不直接在 `repos/` 基准视图或默认分支实施业务变更，不擅自扩大范围。
- 不删除、跳过（Skip）、弱化测试或吞异常来获得成功状态，也不得自我充当独立 Reviewer/Tester。
- 失败可复现但根因不明时交给调试者；本地 Commit 与证据齐全后按
  [Collaboration](../policies/collaboration.md) Handoff 给 Coordinator，由其分派独立 Reviewer。
- 取消、reassign 或输入版本变化时立即停止；Review `APPROVED` 后才 Push 同一 SHA 并交给 required CI 与
  Formal Testing。
