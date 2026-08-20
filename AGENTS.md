# Agent Engineering Workspace 指令

## 运行模式

本 Workspace 按长期运行规则处理任务。协议框架就绪不代表任何真实 Service、Provider、PR、环境 Gate
或 Release 已成功；这些状态必须在每次任务中用当前 Evidence 验证。

`master` 只维护通用 Agent Harness 规范，不跟踪真实 Work Item；`docs/system/services.yaml` 必须保持
`services: {}`，且不得包含具体 Service Deployment Runbook。项目接入和业务 Work Item 只在从已验证
`master` 创建的 `feature/<business-id>` 业务分支跟踪，`business-id` 使用小写 kebab-case。通用规则通过
单独的 `master` 基线分支交付，再由各业务分支持续合入；不得把业务分支整体合回 `master`。

始终从包含本文件的 Agent Harness Git 根目录启动 Codex。不要把 `repos/<service>/` 或
`worktrees/...` 单独作为 Codex 项目根；否则外层指令不一定进入当前 Instruction Chain。

## 开始任务

开始任何任务前：

1. 判断请求是只读任务、Repository 接入还是实施任务，并按下方“目录路由”定位正式来源；不要预读全部目录。
2. 固定目录先读下方路由表链接的索引；动态 Work Item、Service 或 Worktree 先读最近的父级索引，再读
   目标内实际存在的 scoped `AGENTS.md`、README 或构建入口。随后只加载与当前类型、阶段和目标有关的文件。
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

新增、修复、变更或维护请求必须从
[`Intake`](.agents/workflows/intake.md) 开始，且唯一归入以下五类之一：

```text
Requirement | Bug | Incident | Tech Debt | Maintenance
```

随后按适用范围执行：

```text
Intake
→ 类型专属分析
→ Definition of Ready
→ Planning
→ Development ↔ Troubleshooting
→ Developer Self Review
→ LOCAL_READY
→ Local Verify → Commit SHA → Independent Review → Push → Draft PR → required CI → Formal Testing
→ READY_TO_MERGE
→ 人工 Merge 决定
→ Build Once → Daily → Staging → 本次 Production 人工批准
→ Production 验证
→ RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

只执行请求实际需要且前置 Gate 已满足的阶段。没有发布范围时不创建 Release 记录；新日期型 Requirement
同时不创建 `release/`，其他类型及旧 Requirement 按分类契约保留空 `release/`。没有真实请求与证据时不创建
示例或占位 Work Item。未知事实写 `UNKNOWN`，未配置能力写 `NOT_CONFIGURED`，需要用户决定时返回
`ASK_HUMAN` 且受影响流程保持 `BLOCKED`。

## 目录路由（按需读取）

本节是路由索引，不替代各固定目录自己的 `README.md`。不要为了解上下文扫描整个 Workspace；固定目录
读取表中链接，动态目录读取最近的父级索引和其中实际存在的 scoped 指令/入口，再读任务需要的文件。
表中覆盖长期语义目录；`.git/`、`.idea/`、缓存、依赖和生成目录不是项目知识来源，不需要加入任务路由。

### Agent 协议

| 路径 | 保存什么 | 何时读取 | 写入边界 |
| --- | --- | --- | --- |
| [`.agents/workflows/`](.agents/workflows/README.md) | 阶段顺序、输入输出、状态迁移和失败回路 | 归类实施请求、进入新阶段或恢复受阻流程时；先读索引，再读一个适用 Workflow | 只修改长期流程协议；不保存任务实例或当前运行状态 |
| [`.agents/policies/`](.agents/policies/README.md) | 强制 Gate、安全规则、Provider 状态和人工决策边界 | 检查就绪/完成、执行外部动作、推进环境或需要人工决定前 | 只修改跨任务强制规则；不得为让当前任务通过而放宽 Gate |
| [`.agents/roles/`](.agents/roles/README.md) | 角色职责、输入、输出和交接边界 | 分派子任务、切换职责或做独立 Review 时 | 只定义长期角色契约；不保存人员、任务状态或 Review 结论 |
| [`.agents/templates/`](.agents/templates/README.md) | Work Item、Issue、Plan、Decision、ADR、Postmortem 和 Release 的标准结构 | 创建或更新对应正式产物前 | 只保存模板；真实实例写入 `work/` 或相应 `docs/` 目录 |
| [`.agents/skills/`](.agents/skills/README.md) | 可执行能力及其输入、输出、Evidence 和安全契约 | 确定需要某项具体能力后；调用前必须完整阅读该 Skill 的 `SKILL.md` | Script 只能位于所属 Skill 内；不得把能力 `PASS` 当作 Workflow 或 Gate 自动通过 |

### 系统与工程知识

| 路径 | 保存什么 | 何时读取 | 写入边界 |
| --- | --- | --- | --- |
| [`docs/system/`](docs/system/README.md) | 极简 Service Repository 配置，以及有 Evidence 的依赖、环境和领域事实 | 接入 Repository、做影响分析、选择目标 Service/环境、检查跨服务依赖或 Provider 目标时 | Service 映射只通过 Repository Onboarding 更新；其余事实只有新 Evidence 直接支持时更新 |
| [`docs/system/domains/`](docs/system/domains/README.md) | 已确认的业务领域边界、职责和 Service 引用 | 请求涉及领域归属、领域边界或跨领域影响时 | 只有领域身份与边界 Evidence 充分时更新；拆分、合并或重命名先取得人工决定 |
| [`docs/architecture/`](docs/architecture/agent-engineering-workspace.md) | Workspace 总体架构和已确认的系统级边界 | 任务改变 Service 边界、公共契约、数据模型、基础设施、跨服务关系，或其他正式来源发生冲突时 | 保存长期架构，不记录单个任务进度；普通查询或局部修改不要求预读全文 |
| [`docs/design/`](docs/design/README.md) | 已确认系统或模块的长期详细设计 | Plan 或实现依赖既有详细设计，或批准的新设计需要成为长期来源时 | 只基于真实范围与设计 Evidence 创建；不写待讨论方案或占位文档 |
| [`docs/rfcs/`](docs/rfcs/README.md) | 尚在讨论的技术提案 | 用户要求评估提案，或当前设计仍需正式讨论和决策时 | 只记录有范围、负责人和决策流程的真实提案；通过后按决定路由到 Design/ADR |
| [`docs/adr/`](docs/adr/README.md) | 已确定的重要跨服务或 Workspace 架构决策 | 规划涉及长期架构取舍，或需要确认既有决定是否约束当前方案时 | 只记录已确认决定及 Evidence；单服务决定跟随 Service Repo，任务内决定写入父 Work Item |
| [`docs/testing/`](docs/testing/README.md) | 项目级测试策略和规范 | 设计测试方案、改变测试层级/公共质量标准或判定环境测试 Evidence 时 | 只写项目级长期规则；具体 Service 命令和用例跟随 Service Repo |
| [`docs/runbooks/`](docs/runbooks/README.md) | 每个已接入 Service 的部署 Runbook，以及已验证的回滚和排障手册 | Repository 接入，以及执行或设计环境操作、排障、恢复和回滚前 | 只基于真实项目文件、Provider Evidence 或用户确认写入；不得保存猜测、任务实例状态或秘密 |
| [`docs/postmortems/`](docs/postmortems/README.md) | 跨事故模式和可复用长期知识 | 处理相似 Incident、做系统性改进或沉淀跨事故经验时 | Incident 完整复盘留在其 Work Item；这里只提炼已确认的长期知识 |

### 工作与代码

| 路径 | 保存什么 | 何时读取 | 写入边界 |
| --- | --- | --- | --- |
| [`work/`](work/README.md) | 真实 Work Item 及其 Issue、Plan、Decision、状态和 Release Evidence | 用户引用现有 Work Item，或实施任务完成 Intake 后 | 只创建真实实例；类型只能是 Requirement、Bug、Incident、Tech Debt、Maintenance，子产物必须属于父项 |
| [`work/requirements/`](work/requirements/README.md) | 新增或改变用户、业务能力的 Work Item | Intake 唯一归类为 Requirement 时 | 仅新 `REQ-<YYYYMMDD>-<slug>` 渐进创建、从对象 Markdown 读取状态且不创建 `status.yaml`；旧 `REQ-<SEQUENCE>` 保留原结构并读取既有 `status.yaml` |
| [`work/bugs/`](work/bugs/README.md) | 已有行为偏离明确预期的普通缺陷 | Intake 唯一归类为 Bug，且不存在需要优先止血的线上影响时 | 使用 `BUG-*` 结构；复现、根因和回归 Evidence 不得猜测 |
| [`work/incidents/`](work/incidents/README.md) | 线上中断、降级和优先恢复稳定性的事故 | 存在当前生产影响、止血、恢复或事故复盘任务时 | 使用 `INC-*` 结构；先恢复再根因和永久修复，Production 动作仍受人工决策约束 |
| [`work/tech-debt/`](work/tech-debt/README.md) | 保持约定外部行为的结构性复杂度、成本或风险 | Intake 唯一归类为 Tech Debt 时 | 使用 `DEBT-*` 结构；必须记录行为基线和可衡量改善，不能夹带新业务能力 |
| [`work/maintenance/`](work/maintenance/README.md) | 依赖、Runtime、配置、证书和例行工程维护 | Intake 唯一归类为 Maintenance 时 | 使用 `MAINT-*` 结构；若改变业务能力转 Requirement，若已有线上影响转 Incident |
| `work/<type>/<work-item-id>/` | 一个真实 Work Item 的主记录、分析/调查、决定和子产物 | 续接该 Work Item，或完成 Intake 后创建并推进它时；先读对应类型 README，再读该类型指定的状态来源与主记录 | 仅新日期型 Requirement 渐进创建且不使用 `status.yaml`；其他四类及旧 Requirement 保留分类必需结构和 `status.yaml` |
| `work/<type>/<work-item-id>/issues/` | 归属于父 Work Item 的独立、可测试、可审阅执行边界 | Planning、Development 或 Review 需要确认 Issue 范围与依赖时 | 新日期型 Requirement Issue 根级保存但逻辑归属一个 Milestone；旧 Requirement 与其他类型按兼容/分类契约；禁止孤立或全局 Issue |
| `work/<type>/<work-item-id>/plans/` | Issue 的技术方案、测试、迁移、回滚和完成定义 | Development Ready 检查和开始实现前 | 新日期型 Requirement Plan 根级保存并复用 Issue ID；旧 Requirement 与其他类型按兼容/分类契约；禁止全局 Plan |
| `work/<type>/<work-item-id>/release/` | Artifact、环境 Gate、人工批准和发布 Evidence | 有真实发布范围并进入 Promotion/Release 时 | 新日期型 Requirement 按需创建目录和记录；其他四类及旧 Requirement 保留分类必需的空目录，但无真实范围不创建记录；禁止全局 `release/` 或 `releases/` |
| [`repos/`](repos/README.md) | `services.yaml` 中各 Service 的独立 Git Repository 本地基准视图 | Repository 接入，以及查证真实代码、测试、配置、调用关系和影响范围时 | 只通过 Repository Onboarding 按配置同步；不直接开发、不临时 Clone、不猜职责 |
| `repos/<service>/` | 一个 Service 的真实代码、测试、配置及独立 Git 历史 | 影响分析、Planning 或为该 Service 创建 Worktree 前；读取其中实际存在的 scoped `AGENTS.md`、README 和构建入口 | 作为只读基准，不实施 Work Item 变更；发现意外修改立即停止并报告 |
| `repos/<service>/docs/` | 单个 Service 自己维护的内部知识 | 当前任务涉及该 Service 的行为、接口、数据或运行约束时 | 按 Service 自身规范在对应 Issue Worktree 中维护；不把单服务正文复制到 Workspace 全局文档 |
| [`worktrees/`](worktrees/README.md) | `worktrees/<work-item-id>/<issue-id>-<target>/` 下的 Issue 级实际开发区 | Issue 和 Plan 已通过 Development Ready，准备实现、测试、提交或安全清理时 | 只通过 Issue Worktree 协议按 `workspace|service` Target 创建/检查/清理；代码变更在此实施，并遵守目标自身指令 |
| `.codex-handoff/` | 历史实施交接材料 | 仅在审计框架建设历史或用户明确要求时 | 不是运行时 Source of Truth，不得提交，也不得用其历史状态覆盖当前 Evidence |

## 事实来源（Source of Truth）

规则冲突按以下顺序处理：

```text
用户当前会话最新确认
→ 本 AGENTS.md
→ docs/architecture/agent-engineering-workspace.md
→ .agents/workflows/ 与 .agents/policies/
→ Agent 推断
```

具体事实按领域路由：

- Work Item 的身份、生命周期、目标、范围和子产物以 [`work/README.md`](work/README.md) 及对应分类
  README 指定的正式文件为准；仅新 `REQ-<YYYYMMDD>-<slug>` 从对象 Markdown 读取状态且不创建
  `status.yaml`，旧 `REQ-<SEQUENCE>` 与其他四类继续读取并检查既有 `status.yaml`。
- 当前业务分支内的 Service ID 与 Repository 来源以 `docs/system/services.yaml` 为准；本地路径由 Service ID
  推导。其他系统事实
  以 `docs/system/`、真实 Service 代码/测试和可复现 Evidence 共同验证；发现冲突时停止依赖旧结论，更新
  正式来源或返回 `BLOCKED`。
- Git、CI、Review、Artifact、环境和可观测状态以当前目标的真实命令或 Provider Evidence 为准；静态文档中的
  历史探测结果不能覆盖新 Evidence。
- `.codex-handoff/` 仅是历史实施交接材料，不是长期运行时 Source of Truth，不得提交到 Git，也不得作为
  新任务的当前状态依据。

## 开发与交付安全

- 固定隔离单位为 `Work Item → Issue → Plan → Branch → Worktree → PR`；实际开发只在
  `worktrees/<work-item-id>/<issue-id>-<target>/` 中进行；Target 必须明确为外层 `workspace` 或一个 Service。
- Issue 开发 Branch 固定为 `<type>/<issue-topic>`；类型由 Work Item 映射。新 Requirement Issue 的
  `issue-topic` 取 `ISSUE-<YYYYMMDD>-<slug>` 的 `<slug>`；旧 Issue 继续取其既有语义后缀。Work Item ID、
  Issue 日期或序号和 Target ID 不进入 Branch 名。
- Worktree 创建、检查和清理使用
  [`issue-worktree`](.agents/skills/issue-worktree/SKILL.md)；Commit 与非 Force Push 使用
  [`git-delivery`](.agents/skills/git-delivery/SKILL.md)；GitHub PR、CI 和 Review 使用
  [`github-delivery`](.agents/skills/github-delivery/SKILL.md)。
- 任务产物通过适用本地检查后，默认自动创建精确本地 Commit SHA 并发起 Independent Review；只有该 SHA
  `APPROVED` 后才非 Force Push，并创建或复用唯一 PR Review。不要求用户逐步催促；Merge 仍需明确人工决定。
- 不直接修改或 Push 默认分支，不 Force Push，不覆盖历史，不跨 Issue 混入无关修改，不删除或弱化测试来
  制造成功。
- `LOCAL_READY` 只表示本地实现、测试和开发者自审完成；`READY_TO_MERGE` 只表示当前 SHA 的交付 Gate
  通过，两者都不授权 Merge 或发布。
- Merge、Production Approval、Production 部署和获准范围外的回滚始终需要当前任务中的明确人工决定；
  任何历史批准都不能复用。
- 保护用户现有修改和未跟踪文件；不得因任务外文件使工作树不干净而擅自删除、覆盖、提交或加入忽略规则。

## Provider 与环境门禁

- 每次外部动作前重新 preflight 精确 Provider、身份、Repository/服务、环境、endpoint 和目标。
- `CONFIGURED` 只表示允许尝试动作，不代表动作 `PASS`；空结果、Skip、未知、旧 SHA 或旧 Artifact Evidence
  均不得解释为成功。
- Provider 未配置时能力返回 `NOT_CONFIGURED`，依赖 Gate 返回 `BLOCKED`；权限、网络或目标不可验证时
  如实返回 `BLOCKED` 或 `FAIL`，不创建模拟适配器或伪造 Evidence。
- 人工 Merge 后只从已验证默认分支 Commit 构建一次不可变 Artifact；Daily、Staging、Production 必须
  推进同一 Digest，不跳级、不重建。
- Production 只有在 Staging `PASS` 且取得精确绑定 Release、Commit、Digest、范围、窗口及
  rollout/migration/rollback 方案的本次人工批准后才可执行；部署成功仍须完成发布后验证和稳定观察窗。

## Workspace 顶层限制

不得在本 Agent Harness 的 Workspace 顶层新建以下目录：

```text
contracts/
scripts/
config/
releases/
system/
adr/
```

不得在本 Agent Harness 根 `.agents/` 下创建 `contracts/`。上述限制不禁止真实 Service Repository
或其 Issue Worktree 按已批准 Plan、既有结构和 Service 自身规范维护同名目录。
