# 完成定义（Definition of Done）

## 目的

定义实现、Work Item 和 Release 可以声明完成的证据。完成必须基于结果，不基于 Agent 的自我声明。

## 本地实现完成条件（LOCAL_READY）

每个 Issue 必须满足：

- [Issue](../templates/issue.md) 的验收标准全部可追溯到验证证据；
- 实现与已批准 [Plan](../templates/plan.md) 一致，额外范围已移除或重新决策；
- 新行为有适当测试，Bug 修复有能防止同一根因复发的回归测试；
- 原失败测试、相关测试、模块测试和适用的集成测试已分层通过；
- 开发者自审已完成，发现的问题已修复并重新验证；
- 相关 Source of Truth 已更新，重要决策使用
  [Decision](../templates/decision.md) 或 [ADR](../templates/adr.md) 记录；
- 没有通过删除、Skip、弱化断言、吞异常或不合理 Timeout 掩盖失败；
- 回滚方式、剩余风险和明确延期项已记录。

满足以上条件可产生 `LOCAL_READY`。它只表示本地实现就绪，不代表已 Push、PR、CI、独立 Review、
Merge 或发布。

## 交付实现完成条件

每个 Issue 在本地实现完成后还必须按固定顺序满足：

- 已创建非 amend 本地 Commit，独立 Reviewer 对该精确 SHA 给出 `APPROVED`；阻塞性意见已修复、重新测试、
  Commit 和复审；
- 该 SHA 已按授权非 Force Push，本地 Commit SHA 与远端 Head SHA 一致；
- Draft PR 或 MR 已关联精确 Issue、Repository、Head、Base 和同一 SHA，且没有未解决阻塞项；
- 当前 PR Head SHA 的全部 required CI 检查有真实 `PASS` 证据；
- 独立 Tester 已按 [Testing](../workflows/testing.md) 对同一 SHA 完成 Formal Testing 并给出 `PASS`；
- PR Provider 证明当前 PR、Head SHA、Review 与阻塞项状态；以上同一 SHA 的条件聚合为 `READY_TO_MERGE`；
- Git、CI、Review 或 Testing 的必需 Provider/执行能力未配置时按 [Provider 状态](provider-status.md) 保持
  `BLOCKED`，不得以 `LOCAL_READY` 代替交付完成。

`READY_TO_MERGE` 只表示交付 Gate 满足，不是 Merge、自动合并或人工批准。Merge 始终需要人工明确
决定，且本完成定义不授权 Agent 执行 Merge。

## 分类完成条件

- **Requirement**：端到端业务场景或等价的验收标准验证通过。
- **Bug**：根因已确认，回归测试在修复前能暴露问题并在修复后通过。
- **Incident**：服务已稳定，永久修复或明确跟踪项已建立，时间线、根因、行动项和
  [Postmortem](../templates/postmortem.md) 已完成；长期知识不重复 Incident 正文。
- **Tech Debt**：约定的改善指标已验证，必须保持的行为未改变，没有遗留无主迁移步骤。
- **Maintenance**：兼容性、迁移和回滚验证完成，当前与目标状态已更新为事实。

## Work Item 完成条件

父 Work Item 只有在所有必需 Issue 均满足交付实现完成条件、依赖关闭、跨 Issue 验证完成、
文档一致且未解决的风险已被接受时，才可标记完成。取消或延期的 Issue 必须保留理由与责任归属。

## Release 完成条件

实现完成不等于 `RELEASED`。Release 还必须满足：

- [Release 记录](../templates/release.md) 归属于父 Work Item；
- 同一不可变 Artifact 逐级通过 [Environment Gates](environment-gates.md)；
- Production 已取得本次发布的人工批准；
- 发布后健康检查、冒烟测试、技术指标、错误率、业务验证和稳定观察窗均有证据；
- 若回滚，已记录回滚结果和后续处理，不能标记为成功发布。

## 结果

- 所有适用条件有证据：`PASS`。
- 任一验证失败：`FAIL`。
- 证据、审阅、批准或依赖缺失：`BLOCKED`。
- Provider 未配置时按 [Provider 状态](provider-status.md) 返回 `NOT_CONFIGURED`，Release 保持
  `BLOCKED`，不得声明 `PASS`。
