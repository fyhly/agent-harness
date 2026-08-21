# Agent Engineering Workspace 指令

## 运行模式

本 Workspace 按长期运行规则处理任务。协议框架就绪不代表任何真实 Service、Provider、PR、环境 Gate
或 Release 已成功；这些状态必须在每次任务中用当前 Evidence 验证。

`master` 只维护通用 Agent Harness，`docs/system/services.yaml` 必须保持 `services: {}`，且不得包含具体
Service Deployment Runbook。项目接入只发生在从已验证 `master` 创建的 `feature/<business-id>` 业务分支，
`business-id` 使用小写 kebab-case。通用规则通过单独的 `master` 基线分支交付，再由各业务分支合入；
不得把业务分支整体合回 `master`。

始终从包含本文件的 Agent Harness Git 根目录启动 Codex。不要把 `repos/<service>/` 或
`worktrees/...` 单独作为 Codex 项目根；否则外层指令不一定进入当前 Instruction Chain。

## 开始任务

开始任何任务前：

1. 判断请求是只读任务、Repository 接入还是实施任务，并按下方“目录路由”定位正式来源；不要预读全部目录。
2. 固定目录先读下方路由表链接的索引；动态 Work Item、Service 或 Worktree 先读最近的父级索引，再读
   目标内实际存在的 scoped `AGENTS.md`、README 或构建入口。随后只加载与当前类型、阶段和目标有关的文件。
   任何实施任务在 Intake 前必须通过 [Policy 索引](.agents/policies/README.md) 完整读取
   [Human Decision](.agents/policies/human-decision.md)；`AGENTS.md` 只负责路由，规则正文以 Policy 为准。
3. 检查用户是否引用了现有 Work Item；能够唯一对应时续接该对象，不能唯一对应时不得猜测或重复创建。
4. 在产生副作用前确认精确目标、允许范围、当前 Git 状态、Provider 状态和必要人工决定。
5. 父 Agent 可以自主决定是否以及如何使用内置 Subagent、Claude Code、Qoder CLI 来提高效率、覆盖面和
   Token 利用率；使用前读取 [Subagent Coordination](.agents/policies/subagent-coordination.md) 和目标
   [Role](.agents/roles/README.md)，由父 Agent 按当前任务决定 Provider、Role、上下文、串并行和 Worktree。

## 默认任务路由

### 只读任务

解释、审查、诊断、查询和状态报告默认只读。可以检查文件、Git、测试与 Provider Evidence，但除非用户
同时明确要求修改，否则不创建 Work Item、不改文件、不提交、不 Push，也不执行外部写动作。

### Repository 接入

用户明确要求接入已有 Git Repository，且不要求修改项目代码、实现需求或执行部署时，直接执行
[`Repository Onboarding`](.agents/workflows/repository-onboarding.md)，不进入 Intake，也不创建 Work Item、
Issue、Plan 或 Release。

若当前不在匹配 `feature/<business-id>` 的业务分支，先从当前已验证的远程 `master` 创建或切换到用户确认
的业务分支；业务身份不明确时返回 `ASK_HUMAN`，不得用 Service ID 猜测。Repository Onboarding Skill
必须拒绝在其他分支执行 `onboard`，并拒绝其他分支上的非空 Service 配置。

接入以 [`docs/system/services.yaml`](docs/system/services.yaml) 为唯一项目配置：先登记用户确认的
`<service>: <repository>`，再由
[`repository-onboarding`](.agents/skills/repository-onboarding/SKILL.md) 同步并检查
`repos/<service>/`，最后基于真实项目文件、只读 Provider Evidence 或用户确认生成
`docs/runbooks/<service>-deployment.md`。路径、默认分支和 Runbook 路径均由 Service ID 推导，不重复配置。

无法验证 Repository 或完整部署方式时，接入保持 `BLOCKED`；不得猜测部署命令、创建占位 Runbook、修改
项目代码、安装依赖、运行构建或测试、创建 PR，或触发任何环境部署。若同一请求还包含代码或业务变更，
Repository 接入完成后再按实施任务进入 Intake。

### 实施任务

新增、修复、变更或维护请求先进入
[`Intake`](.agents/workflows/intake.md)，并按
[`Workflows`](.agents/workflows/README.md) 与对应类型 Workflow 选择后续阶段；Work Item 只能归入以下五类之一：

```text
Requirement | Bug | Incident | Tech Debt | Maintenance
```

阶段顺序、输入输出、适用 Policy 和失败回路以当前 Workflow 为准；只读取请求实际需要的阶段和规则。
没有发布范围时不创建 Release；没有真实请求与证据时不创建示例或占位 Work Item。

## 目录路由（按需读取）

本节是路由索引，不替代各固定目录自己的 `README.md`。不要为了解上下文扫描整个 Workspace；固定目录
读取表中链接，动态目录读取最近的父级索引和其中实际存在的 scoped 指令/入口，再读任务需要的文件。
表中覆盖长期语义目录；`.git/`、`.idea/`、缓存、依赖和生成目录不是项目知识来源，不需要加入任务路由。

### Agent 协议

| 路径 | 入口与下一跳 | 何时读取 |
| --- | --- | --- |
| [`.agents/workflows/`](.agents/workflows/README.md) | 先读索引，再读当前适用的一个 Workflow | 归类实施请求、进入新阶段或恢复受阻流程时 |
| [`.agents/policies/`](.agents/policies/README.md) | 先读索引，再读 Workflow 声明的 Policy；Human Decision 是 Intake 前唯一固定前置 | 检查就绪/完成、执行外部动作或需要人工决定前 |
| [`.agents/roles/`](.agents/roles/README.md) | 进入角色时读取对应 Role | 分派、切换职责或进行独立 Review 时 |
| [`.agents/templates/`](.agents/templates/README.md) | 创建正式产物前读取对应 Template | 创建或更新 Work Item、Issue、Plan、Decision、ADR、Postmortem 或 Release 时 |
| [`.agents/skills/`](.agents/skills/README.md) | 确定具体动作后读取对应 Skill 的完整 `SKILL.md` | 执行某项可执行能力前 |

### 系统与工程知识

| 路径 | 入口与下一跳 | 何时读取 |
| --- | --- | --- |
| [`docs/system/`](docs/system/README.md) | Service 配置、依赖、环境和领域事实的正式入口 | 接入 Repository、做影响分析或选择目标 Service/环境时 |
| [`docs/system/domains/`](docs/system/README.md) | 读取对应领域边界与 Service 引用 | 请求涉及领域归属或跨领域影响时 |
| [`docs/architecture/`](docs/architecture/agent-engineering-workspace.md) | Workspace 总体架构与系统级边界 | 改变公共契约、基础设施、服务边界或出现正式来源冲突时 |
| [`docs/design/`](docs/design/README.md) | 详细设计入口 | Plan 或实现依赖既有详细设计时 |
| [`docs/rfcs/`](docs/rfcs/README.md) | 讨论中技术提案入口 | 评估尚未决定的技术提案时 |
| [`docs/adr/`](docs/adr/README.md) | 已决定的跨服务/Workspace 架构决定 | 规划涉及长期架构取舍时 |
| [`docs/testing/`](docs/testing/README.md) | 项目级测试策略入口 | 设计测试方案或判定环境测试 Evidence 时 |
| [`docs/runbooks/`](docs/runbooks/README.md) | 已验证操作手册入口 | Repository 接入或环境操作、排障、恢复和回滚前 |
| [`docs/postmortems/`](docs/postmortems/README.md) | 跨事故长期知识入口 | 处理相似 Incident 或沉淀跨事故模式时 |

### 工作与代码

| 路径 | 入口与下一跳 | 何时读取 |
| --- | --- | --- |
| [`work/`](work/README.md) | Work Item 分类、身份、子产物和状态入口 | 引用现有 Work Item 或 Intake 完成后 |
| [`work/requirements/`](work/requirements/README.md) | Requirement 类型入口 | Intake 归类为 Requirement 时 |
| [`work/bugs/`](work/bugs/README.md) | Bug 类型入口 | Intake 归类为 Bug 时 |
| [`work/incidents/`](work/incidents/README.md) | Incident 类型入口 | 存在线上影响、止血或恢复任务时 |
| [`work/tech-debt/`](work/tech-debt/README.md) | Tech Debt 类型入口 | Intake 归类为 Tech Debt 时 |
| [`work/maintenance/`](work/maintenance/README.md) | Maintenance 类型入口 | Intake 归类为 Maintenance 时 |
| `work/<type>/<work-item-id>/` | 先读父级索引，再读实际 `AGENTS.md`、README、主记录与 `status.yaml` | 续接具体 Work Item 时 |
| `work/<type>/<work-item-id>/issues/` | 读取同名 Issue，确认范围与依赖 | Planning、Development 或 Review 需要 Issue 边界时 |
| `work/<type>/<work-item-id>/plans/` | 读取同名 Plan，确认实现、验证和回滚 | Development Ready 或开始实现前 |
| `work/<type>/<work-item-id>/release/` | 读取实际 Release Evidence | 存在真实发布范围并进入 Release 时 |
| [`repos/`](repos/README.md) | Service Repository 基准入口 | Repository 接入或查证真实 Service 时 |
| `repos/<service>/` | 读取真实 Service 的 scoped 指令、README 和构建入口 | 影响分析、Planning 或 Service 开发前 |
| [`worktrees/`](worktrees/README.md) | Issue Worktree 路由入口 | Issue/Plan 通过 Development Ready 后 |
| `.codex-handoff/` | 历史交接材料，不是当前 Source of Truth | 仅审计历史或用户明确要求时 |

## 事实来源（Source of Truth）

规则冲突按职责路由，不以根入口或架构副本覆盖 Workflow/Policy 正文：

- 用户当前会话的最新确认优先；本文件只负责入口、加载协议、Source of Truth 路由和不可绕过的元约束。
- Workspace 总体架构与系统级边界以[架构文档](docs/architecture/agent-engineering-workspace.md)为准；阶段顺序、
  输入输出和状态迁移以适用的 [Workflow](.agents/workflows/README.md) 为准。
- 允许、禁止、阻塞和人工决定条件以[Policy 索引](.agents/policies/README.md)及其链接的正式正文为准；Role、
  Template 和 Skill 同理，不在本文件复制其规则。
- 缺少正式来源或当前证据时写 `UNKNOWN`、`NOT_CONFIGURED` 或 `BLOCKED`，不得由 Agent 推断成功。

具体事实按领域路由：

- Work Item 的身份、生命周期、目标、范围和子产物以 [`work/README.md`](work/README.md) 及对应分类
  README 指定的正式文件为准；新日期型 Requirement 从对象 Markdown 读取状态且不创建 `status.yaml`，
  旧 Requirement 与其他四类继续读取既有 `status.yaml`。
- 当前业务分支内的 Service ID 与 Repository 来源以 `docs/system/services.yaml` 为准；本地路径由 Service ID
  推导。其他系统事实
  以 `docs/system/`、真实 Service 代码/测试和可复现 Evidence 共同验证；发现冲突时停止依赖旧结论，更新
  正式来源或返回 `BLOCKED`。
- Git、CI、Review、Artifact、环境和可观测状态以当前目标的真实命令或 Provider Evidence 为准；静态文档中的
  历史探测结果不能覆盖新 Evidence。
- `.codex-handoff/` 仅是历史实施交接材料，不是长期运行时 Source of Truth，不得提交到 Git，也不得作为
  新任务的当前状态依据。

## 开发与交付安全

- 分支、Worktree、任务外文件、同步、远端核对、清理和交付 Provider 路由统一遵守
  [Delivery Safety](.agents/policies/delivery-safety.md)；本文件只提供入口，不复制该 Policy 正文。
- 具体动作通过适用的 Workflow 和 Skill 路由；本地完成、交付和 Review 的状态不得由本文件代替真实 Evidence。
- Merge、Production Approval、Production 部署和批准范围外的回滚始终需要当前任务中的明确人工决定，任何历史
  批准都不能复用。

## Provider 与环境门禁

- 外部动作前读取适用 Workflow、[Provider Status](.agents/policies/provider-status.md) 和
  [Delivery Safety](.agents/policies/delivery-safety.md)，按当前目标执行 preflight；本文件不固定 Provider、
  Endpoint、认证或环境状态。
- 环境推进与发布验证以 [Promotion Workflow](.agents/workflows/promotion.md)、[Release Workflow](.agents/workflows/release.md)
  和 [Environment Gates](.agents/policies/environment-gates.md) 为准；未配置或无法验证的能力保持
  `NOT_CONFIGURED`/`BLOCKED`，不得伪造 `PASS`。

## Workspace 结构边界

Workspace 顶层和 `work/` 的结构限制以[架构 §3.4](docs/architecture/agent-engineering-workspace.md)和
[Delivery Safety](.agents/policies/delivery-safety.md)为准；本文件只保留该入口，不复制禁建目录或清理规则。
