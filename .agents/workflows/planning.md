# 规划工作流（Planning）

## 目的

把一个已归类的父 Work Item 拆为可独立开发、测试和 Review 的 Issue，并为每个 Issue 形成可执行
Plan。Planning 回答“如何做和如何证明完成”，不执行代码、环境或 Provider 动作。

## 输入

- 已通过 Intake 的父 Work Item，格式为
  [Requirement](../templates/requirement.md)、[Bug](../templates/bug.md)、
  [Incident](../templates/incident.md)、[Tech Debt](../templates/tech-debt.md) 或
  [Maintenance](../templates/maintenance.md)；
- 验收标准、范围、非目标、约束、风险和已知依赖；
- 架构、系统知识、设计文档、ADR、真实代码和现有惯例等可用证据；
- 已确认 [Decision](../templates/decision.md) 及未决问题。
- 执行目标按 `target_type` 区分：`service` 绑定 `services.yaml` 中已确认的 Service；`workspace` 不绑定 Service，目标为 Agent Harness/master 基线且不创建 Service Worktree；两者共享 Planning、DoR 和 Review 契约。

## 触发条件

已通过 [Intake](intake.md) 且已有父 Work Item 需要拆分 Issue/Plan 时进入 Planning；沿用既有上游路由，不在此重复分类。

## 流程

1. 检查父 Work Item 的 [Definition of Ready](../policies/definition-of-ready.md)；缺项先补证据或阻塞。
2. 基于真实资料确认现有架构和受影响服务/模块，不根据目录或 Repo 名称猜职责。
3. 按小、独立、可测试、可审阅拆分
   [Issue](../templates/issue.md)，允许同一 Service 多 Issue，并记录依赖图。
4. 为每个 Issue 明确上下文、范围、非目标、验收标准与父级目标的映射，并分配父 Work Item 内唯一的
   `ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>` ID；语义后缀还必须在当前 Service 的 Branch
   命名空间内唯一。
5. 使用 [Plan 模板](../templates/plan.md) 记录技术方案、受影响模块、API/事件/数据库变化、
   实现步骤和错误处理。
6. 补全测试计划、迁移、回滚、风险、相关 ADR 和完成标准。
7. 重大长期架构变化使用 [ADR 模板](../templates/adr.md)；必须由用户决定的内容按
   [Human Decision](../policies/human-decision.md) 阻塞。
8. 对每个 Issue 复核 Development Ready，并给出可执行顺序和并行边界。

## 输出

- 按 `target_type` 输出：`service` 目标报告已确认 Service；`workspace` 目标报告 Workspace/master 基线且 `service: NOT_APPLICABLE`；两者均包含属于父 Work Item 的 Issue 清单和依赖图。
- 每个 Issue 的完整 Plan、测试策略、迁移/回滚和风险；
- 验收标准到 Issue、测试和 DoD 的追踪关系；
- 决策记录、ADR 引用、DoR 结果和下一动作。

## 推进条件

- 父级 DoR `PASS` 后才做正式拆分；每个 Issue Development Ready `PASS` 后才进入 Development；
- Issue、Plan 必须归属于具体 Work Item，不创建全局 `issues/` 或 `plans/`；
- 破坏性变更、公共 API 或事件、核心数据模型、服务边界或关键基础设施变化必须人工决策；
- Plan 必须包含测试与回滚，不能用“实现时再决定”代替关键安全条件。

## 失败状态

- `BLOCKED`：缺少系统证据、父级验收标准、依赖信息或可行验证/回滚方案。
- `ASK_HUMAN`：多个合理方案会改变产品行为、范围、架构边界、成本或安全风险。
- `FAIL`：Issue 不能独立测试/Review、Plan 无法覆盖父级目标，或依赖图自相矛盾；重新拆分。

不适用状态：`NOT_CONFIGURED`。Planning 只回答「如何做和如何证明完成」，不执行代码、环境或 Provider 动作
（见「目的」），因此不存在需要 preflight 的外部能力，该状态在本阶段结构上不可能触发。所需外部能力的配置
状态由 Plan 记录为待验证条件，在 Development 及后续阶段判定。
