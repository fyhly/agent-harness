# 模板（Templates）

本目录只定义可复制的 Markdown 结构，不保存真实 Work Item 或交付实例。

## 模板清单

| 类别 | 模板 |
| --- | --- |
| 工作项 | [Requirement](requirement.md)、[Bug](bug.md)、[Incident](incident.md)、[Tech Debt](tech-debt.md)、[Maintenance](maintenance.md) |
| Requirement 设计与拆分 | [Solution](solution.md)、[Milestone](milestone.md) |
| 执行产物 | [Issue](issue.md)、[Plan](plan.md)、[Release](release.md) |
| 决策与复盘 | [Decision](decision.md)、[ADR](adr.md)、[Postmortem](postmortem.md) |

## Requirement 产物链

Requirement 按 `Requirement → Solution → Milestone → Issue → Plan` 拆分，但只在存在真实范围或执行边界时渐进创建：Requirement 可以先独立存在；确认需要设计时创建 Solution，存在可验收阶段时创建 Milestone，存在独立执行边界时创建 Issue，Issue 需要实施方案时才创建同名 Plan。不得预建空文件、示例实例或未来可能使用的脚手架。

- `work/requirements/REQ-<YYYYMMDD>-<slug>/requirement.md` 使用 [Requirement](requirement.md)；
- 同目录 `solution.md` 使用 [Solution](solution.md)；
- `milestones/MS-<YYYYMMDD>-<slug>/README.md` 使用 [Milestone](milestone.md)；
- `issues/ISSUE-<YYYYMMDD>-<slug>.md` 使用 [Issue](issue.md)，且只能归属一个 Milestone；
- `plans/ISSUE-<YYYYMMDD>-<slug>.md` 使用 [Plan](plan.md)，文件名和 ID 复用对应 Issue ID；
- Decision 和 Release 按需创建，不为尚未发生的决定或发布预建实例。

日期型 Issue ID 仅适用于 Requirement；Bug、Incident、Tech Debt 和 Maintenance 的 Issue 保留 `ISSUE-<至少三位序号>-<slug>`。Plan 在所有类型中都复用对应 Issue ID。已有旧格式 ID 不迁移、不重命名。

## 使用规则

1. 五种 Work Item 是全部入口，不新增第六种类型；Solution、Milestone、Issue、Plan、Decision 和 Release 都必须属于具体 Work Item。
2. 使用 `<...>` 填写已确认内容；未知事实写 `UNKNOWN`，不猜测系统、角色、依赖或 Provider 状态。
3. 角色写明实际执行者或 `UNKNOWN`；同一 Issue 的 Developer、Reviewer、Tester 应由相互独立的执行实例或人员承担。
4. 每个对象只有其自身元数据中的一个“状态”字段是权威生命周期状态；人工确认、Merge readiness、环境推进等只记录为 Gate/Evidence。父对象表中的子对象状态只能是明确标注的非权威镜像，冲突时以子对象为准并修正镜像。
5. Evidence 必须给出可验证引用并绑定适用版本、Commit 或 Artifact；未执行动作写 `NOT_RUN`、`PENDING`、`NOT_CREATED` 或适用的未配置/阻塞状态，不得写成成功。
6. Decision 记录 Work Item 内决定；重要跨服务或 Workspace 决策使用 `docs/adr/`，Service 内部 ADR 跟随对应 Repository。

复制模板到正式 Source of Truth 后再填写；不得在本目录创建产物实例。
