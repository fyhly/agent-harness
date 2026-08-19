# 开发工作流（Development）

## 目的

在 Issue 级隔离区按已批准 Plan 实现最小范围的代码和测试，并产生可复核的本地验证证据。

## 输入

- 已通过 Development Ready 的 [Issue](../templates/issue.md) 和
  [Plan](../templates/plan.md)；
- 父 Work Item 的验收标准、决策和适用 ADR；
- `target_type: service` 的目标 Service 真实 [`repos/<service>/`](../../repos/README.md) 基准；`target_type: workspace` 不绑定
  Service、无需 Service Repo；
- Work Item 类型、ID、含语义后缀的 Issue ID 和 `target_type`，用于确定 Branch 与适用的隔离方式；
- `target_type: service` 继续使用目标 Service 的真实 Repo、Service Worktree 和 Issue Worktree Skill；
  `target_type: workspace` 不绑定 Service、不调用 Service Worktree Skill，在 `master` 基线隔离；两类目标共享本 Workflow
  的步骤顺序；
- 现有代码、测试和构建方式，以及适用的交付安全约束。

## 触发条件

仅当当前 Issue 与 Plan 已通过 Development Ready，依赖、目标类型和必要输入均已就绪，且没有未决的产品、架构或范围
决定时，才进入 Development。入口沿用既有 Intake → Planning → Development 路由，不在本 Workflow 重定义上游步骤。

## 流程

1. 确认当前目标、范围、Plan、依赖和未决问题没有变化；[Definition of Ready](../policies/definition-of-ready.md) 的
   Development Ready 必须 `PASS`。目标、范围、Plan、依赖或决定变化时，按 [Human Decision](../policies/human-decision.md)
   停止并重新 Planning/决策。
2. 按 `target_type` 选择隔离：`service` 按 [`worktrees/<work-item-id>/<issue-id>-<service>/`](../../worktrees/README.md)、
   类型分支映射和 Issue ID 的业务语义后缀，调用 [Issue Worktree Skill](../skills/issue-worktree/SKILL.md) 的 `create`，
   创建后用 `inspect` 核对 Repository、Branch、HEAD 和路径关联；`workspace` 不绑定 Service、不调用 Service Worktree
   Skill，在 `master` 基线隔离并核对 Branch、HEAD 和路径。两类目标均禁止在 `repos/` 基准视图开发，并满足
   [Delivery Safety](../policies/delivery-safety.md)。
3. 进入已核对的 Issue Worktree，阅读受影响实现、测试和所有相关调用路径，确定满足 Plan 的最小
   根因级改动。
4. 与行为修改同步新增或更新测试；Bug/Incident 永久修复先建立回归测试。
5. 小步实现并运行最接近改动的验证；失败时进入 [Troubleshooting](troubleshooting.md)，保留证据，
   修复后重新运行受影响层级。
6. 依次运行原失败测试、相关测试、模块测试、适用集成测试和本地场景。
7. 再次 `inspect`，记录路径、Branch、HEAD、工作区状态和变更摘要；执行开发者自审，检查范围、
   错误处理、迁移、回滚、文档和敏感信息；按 [Definition of Done](../policies/definition-of-done.md) 核对本地完成条件。
8. 本地检查与开发者自审通过，且 [Definition of Done](../policies/definition-of-done.md) 的 Local Gate 有真实证据后，
   将验证命令、退出状态、必要输出、自审结果和剩余风险写回对应
   Issue/Plan 与父 Work Item，并产生 `LOCAL_READY`；独立
   [Review](review.md)、PR 和 CI 属于后续 Git 交付阶段，不作为 `LOCAL_READY` 前置。

## 输出

- 限定范围的代码、测试和必要文档修改；
- 可追溯的 Repository、Branch、HEAD 和 Worktree 关联；
- 执行过的验证命令/能力、对象、时间和结果证据；
- 自审结果、剩余风险和 Plan 偏差；
- `LOCAL_READY` 或明确的失败状态，不输出未经验证的成功。

## 推进条件

- Development Ready 必须 `PASS`；
- `create` 与 `inspect` 必须 `PASS`，隔离、分支、测试和数据安全必须满足既定安全约束；
- 产品、架构或范围决策遵循当前人工决策边界；
- `LOCAL_READY` 只要求 Local Gate 与本地实现完成条件有真实证据，不依赖 PR、CI 或独立 Reviewer。

## 失败状态

- `BLOCKED`：缺少 Plan、依赖、Issue Worktree、权限或必要决策；不在错误位置继续开发。
- `ASK_HUMAN`：实现要求改变确认行为、范围、公共契约、核心模型或架构边界。
- `FAIL`：构建、测试、场景或自审失败；进入 Troubleshooting 并保留证据。
- `NOT_CONFIGURED`：Repo 或测试所需能力尚未配置；能力返回该状态，Workflow 为 `BLOCKED`。
