# 开发工作流（Development）

## 目的

在 Issue 级隔离区按已批准 Plan 实现最小范围的代码和测试，并产生可复核的本地验证证据。
Phase 2 只定义协议，不接入真实 Repo、Worktree 或开发 Skill。

## 输入

- 已通过 Development Ready 的 [Issue](../templates/issue.md) 和
  [Plan](../templates/plan.md)；
- 父 Work Item 的验收标准、决策和适用 ADR；
- 目标 Service 的真实 Repo 基准、Issue 级 Branch/Worktree（在后续 Phase 配置后）；
- 现有代码、测试、构建方式和 [Delivery Safety](../policies/delivery-safety.md)。

## 流程

1. 确认当前目标、范围、Plan、依赖和未决问题没有变化；变化时停止并重新 Planning/决策。
2. 确认开发位置为 `worktrees/<work-item-id>/<issue-id>-<service>/`，不在 `repos/` 基准视图开发。
3. 阅读受影响实现、测试和所有相关调用路径，确定满足 Plan 的最小根因级改动。
4. 与行为修改同步新增或更新测试；Bug/Incident 永久修复先建立回归测试。
5. 小步实现并运行最接近改动的验证；失败时进入 [Troubleshooting](troubleshooting.md)。
6. 依次运行原失败测试、相关测试、模块测试、适用集成测试和本地场景。
7. 执行开发者自审，检查范围、错误处理、迁移、回滚、文档和敏感信息。
8. 本地检查与开发者自审通过后更新父 Work Item 证据并产生 `LOCAL_READY`；独立
   [Review](review.md)、PR 和 CI 属于后续 Git 交付阶段，不作为 `LOCAL_READY` 前置。

## 输出

- 限定范围的代码、测试和必要文档修改；
- 执行过的验证命令/能力、对象、时间和结果证据；
- 自审结果、剩余风险和 Plan 偏差；
- `LOCAL_READY` 或明确的失败状态，不输出未经验证的成功。

## 推进条件

- [Definition of Ready](../policies/definition-of-ready.md) 的 Development Ready 必须 `PASS`；
- 隔离、分支、测试和数据安全必须满足 [Delivery Safety](../policies/delivery-safety.md)；
- 产品、架构或范围决策遵循 [Human Decision](../policies/human-decision.md)；
- `LOCAL_READY` 只要求 Local Gate 与
  [本地实现完成条件](../policies/definition-of-done.md) 有真实证据，不依赖 PR、CI 或独立 Reviewer。

## 失败状态

- `BLOCKED`：缺少 Plan、依赖、Issue Worktree、权限或必要决策；不在错误位置继续开发。
- `ASK_HUMAN`：实现要求改变确认行为、范围、公共契约、核心模型或架构边界。
- `FAIL`：构建、测试、场景或自审失败；进入 Troubleshooting 并保留证据。
- `NOT_CONFIGURED`：Repo/Worktree/Test Skill 等所需能力尚未配置；能力返回该状态，Workflow 为 `BLOCKED`。
