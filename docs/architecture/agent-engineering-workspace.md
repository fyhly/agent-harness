# Agent Engineering Workspace 架构设计

## 1. 项目目标

本项目的交付物是**面向 Agent 的研发流程与规范本身**。`.agents/` 下的 Workflow、Policy、Role、Template 和
Skill 是产品正文，不是辅助说明；`docs/`、`work/`、`repos/` 和 `worktrees/` 是这套规范运行所需的知识、任务
和代码承载层。

在此前提下，本 Workspace 同时是一个统一的 Multi-Repo Agent Engineering Workspace：Agent 从 Workspace 根
目录工作，获得整个微服务系统的全局视角，同时保持各服务独立 Git Repository 边界。

规范是否合格由一条判据衡量：Agent 无需扫描全部目录，即可确定入口、当前阶段、适用规则、所需产物、执行
能力和停止条件。

## 2. 核心原则

1. Multi-Repo，不是 Monorepo。
2. 不使用 Git Submodule。
3. `repos/` 是真实代码基准视图。
4. `worktrees/` 是实际开发区。
5. `.agents/` 是本项目的产品正文，定义 Agent 怎么工作。
6. `docs/` 保存系统和工程知识。
7. `work/` 保存实际 Work Item。
8. 顶层结构保持稳定，不随意扩张。
9. 每条规则只有一处权威正文，其余位置只保留索引或链接。
10. 长期文档不保存运行时状态；能力与 Provider 结论一律由逐次 preflight Evidence 产生。
11. 不设置不必要的门禁与测试。每一个 Gate、必需检查和验证要求都必须能说明它防住了哪一类真实失败；说不出来
    的即为多余，应删除或降级为建议。门禁的成本是 Agent 每次都要读它、判它、记录它，因此冗余门禁直接降低
    规范的可用性。

原则 11 不适用于以下四项：Merge、Production Approval、Production 部署，以及批准范围外的回滚。这四项的人工
决定边界与真实不可恢复后果绑定，不因简化而放宽。

## 3. 最终目录

```text
agent-harness/
├── README.md
├── AGENTS.md
├── .agents/
│   ├── README.md
│   ├── workflows/
│   ├── policies/
│   ├── roles/
│   ├── templates/
│   └── skills/
├── docs/
│   ├── system/
│   ├── architecture/
│   ├── design/
│   ├── rfcs/
│   ├── adr/
│   ├── testing/
│   ├── runbooks/
│   └── postmortems/
├── work/
│   ├── requirements/
│   ├── bugs/
│   ├── incidents/
│   ├── tech-debt/
│   └── maintenance/
├── repos/
└── worktrees/
```

### 3.1 分支模型

`master` 是不接入具体项目的通用控制面，只保存协议、架构、模板、Skill 和空的 Service 注册表。每个业务
从已验证 `master` 创建自己的长期业务分支，在该分支保存 `services.yaml` 映射和对应 Deployment Runbook；
`repos/` 仍是被忽略的本地物化结果，不进入任何外层 Branch。

业务分支固定使用 `feature/<business-id>`，`business-id` 为小写 kebab-case 业务含义。通用规则在独立的
`master` 基线分支上审阅并人工合入 `master`，业务分支再定期合入 `master` 更新。业务配置不得随业务
分支整体反向合入 `master`。

**所有分支一律使用 `feature/` 前缀**，不再按 Work Item 类型映射前缀：

| 分支用途 | 命名 |
| --- | --- |
| 业务分支 | `feature/<business-id>` |
| 通用规则基线分支 | `feature/<issue-topic>`，从已验证 `gitlab/master` 创建，审阅后人工合入 `master` |
| Service Issue 开发分支 | `feature/<issue-topic>`，`issue-topic` 取自 `ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>` 的语义后缀 |

`issue-topic` 不包含 Work Item ID、Issue 序号或 Service ID。仓库中已存在的 `chore/*` 分支是本约束确立前的
历史命名，不作为新分支的样板。

### 3.2 层级职责契约

本节是各层职责的唯一权威定义。任何一段正文放在哪一层，由「该层只回答什么」决定；不属于本层的内容只保留
索引或链接。一致性检查以本表为判据。

| 层级 | 只回答什么 | 不保存什么 |
| --- | --- | --- |
| `AGENTS.md` | 请求进入哪个入口、如何逐层加载、事实去哪里找 | Workflow 步骤、Policy 条款、运行时状态 |
| `.agents/workflows/` | 当前阶段做什么、先后顺序、输入输出、引入哪些 Policy | Policy 规则正文、Provider 命令、运行时状态 |
| `.agents/policies/` | 什么条件允许、禁止、阻塞或要求人工决定 | 执行顺序、任务实例状态、运行时状态 |
| `.agents/roles/` | 当前职责、输入输出和交接边界 | Workflow 状态、长期身份 |
| `.agents/templates/` | 正式产物的字段和结构 | 真实 Work Item、Issue、Plan 或 Release |
| `.agents/skills/` | 一个具体动作如何安全执行并产生 Evidence | Workflow 或 Gate 的最终结论 |
| `docs/architecture/` | Workspace 总体架构与已确认的系统级边界 | Workflow 步骤、Policy 条款、运行时状态 |
| `docs/`（其余） | 已验证的长期系统与工程知识 | 当前任务进度、当前机器或 Provider 状态 |
| `work/` | 真实任务的目标、决定、计划、状态和 Evidence 引用 | 跨任务通用规则 |
| `repos/` | 已接入 Service 的只读代码基准 | Work Item 修改 |
| `worktrees/` | Issue 级隔离开发区 | 长期知识或全局任务状态 |

### 3.3 Agent 阅读路径

```text
根 AGENTS.md
→ 唯一任务入口 / Workflow
→ Workflow 声明的当前阶段 Policy
→ 按需 Role、Template、Skill
→ 当前 Work Item 与目标代码/知识
→ 实时 Evidence
→ 阶段 Gate、回顾汇报与下一阶段
```

每一跳必须由上游索引或 Workflow 显式引用。Agent 不依赖全目录扫描、文件名猜测，也不依赖长期文档中的
历史运行状态。

### 3.4 结构不变量

以下条件可被机械检查，任一不满足即为结构缺陷：

1. `AGENTS.md` 不包含 Workflow 步骤正文或 Policy 规则正文，只包含路由、加载协议、Source of Truth 路由和
   不可绕过的元约束。
2. 每个 Workflow 显式声明自己的触发条件，以及每个阶段必须读取的 Policy；Policy 引用挂在对应流程步骤上，
   不只堆在文件末尾。
3. 每条规则只有一处权威正文；其余出现位置只能是链接。
4. 长期文档（`AGENTS.md`、`README.md`、`.agents/`、`docs/`）不包含运行时或 Provider 状态断言。
5. 全部内部相对链接可解析，无断链。
6. Workflow 的状态词表一致：`BLOCKED`、`ASK_HUMAN`、`FAIL`、`NOT_CONFIGURED`；额外状态必须在该 Workflow
   中说明理由。
7. 通用交付链不把 Repository 强制路由到特定 Provider；Provider 由 `docs/system/services.yaml` 的实际来源
   与逐次 preflight 决定。
8. Workspace 顶层不出现被禁止的目录；`work/` 下不出现全局 `issues/`、`plans/`、`releases/`。

## 4. Agent 协议

`.agents/` 按职责分为：

- Workflow：定义阶段、顺序和状态迁移；
- Policy：定义强制规则与推进 Gate；
- Role：定义职责、输入、输出和交接；
- Template：定义研发产物结构；
- Skill：定义具体能力的执行契约。

协议只描述可验证的推进条件。依赖外部 Provider 的动作在未配置时必须返回 `NOT_CONFIGURED` 或 `BLOCKED`，不得伪造成功。

## 5. 系统知识与 Work Item 模型

`docs/system/services.yaml` 只保存 `<service>: <repository>` 的极简项目配置，驱动 `repos/` 本地物化；
路径、默认分支和部署 Runbook 路径均由该映射推导。依赖、环境和领域仍只保存有 Evidence 的系统事实。
没有真实证据时使用合法空结构或明确的 `UNKNOWN`、`NOT_CONFIGURED`，不得根据 Repo 名称猜测职责。
该配置按 Branch 隔离：`master` 固定为空 mapping，业务分支保存本业务的一个或多个 Service。

`work/` 只接受 Requirement、Bug、Incident、Tech Debt、Maintenance 五类 Work Item。Issue、Plan、Decision 和 Release 必须归属于具体父 Work Item，不建立全局集合。

文档维护优先更新已有正式来源（Source of Truth），并在变更后检查协议、架构、系统知识和 Work Item 引用的一致性。

## 6. Multi-Repo 与本地开发闭环

`repos/<service>/` 是 `docs/system/services.yaml` 的本地物化结果，也是服务的独立 Git Repository 基准；
它不是 Submodule，也不直接承载 Work Item 修改。运行时 Repo 由外层 `.gitignore` 排除，避免外层
Repository 收录嵌套 Repo 或 Gitlink。

纯接入已有 Repository 是 Workspace 基础操作，不创建 Work Item、Issue、Plan 或 Release：

```text
用户确认 Service + Repository
→ services.yaml
→ Repository Onboarding
→ repos/<service>/
→ docs/runbooks/<service>-deployment.md
```

配置只含 Service ID 与 Repository；本地路径固定为 `repos/<service>/`，默认分支来自 Remote HEAD，
Runbook 路径固定为 `docs/runbooks/<service>-deployment.md`。接入只允许安全 Clone、匹配 Origin 的干净默认
分支 fast-forward 与只读检查；部署方式必须来自真实项目文件、Provider 只读 Evidence 或用户确认，并固定
记录项目与目标、环境与流水线、部署步骤、部署后验证、回滚与人工边界五部分。缺少可信部署方式时整体
接入 `BLOCKED`，不创建占位 Runbook，也不执行构建、测试、PR 或部署。

实际开发按 `worktrees/<work-item-id>/<issue-id>-<service>/` 隔离。同一 Work Item、同一 Service
允许多个 Issue，各自使用 `<type>/<issue-topic>` Branch 和独立 Worktree；`issue-topic` 直接取自
`ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>` 的语义后缀，不包含 Work Item ID、Issue 序号或
Service ID。创建、检查和安全清理由
[Issue Worktree Skill](../../.agents/skills/issue-worktree/SKILL.md) 完成；操作必须幂等，拒绝路径或
符号链接越界，有未提交变更（dirty）的 Worktree 默认不得清理，且不使用 `--force` 或删除 Branch。

本地闭环固定为：

```text
Requirement
→ Analysis
→ Issue
→ Plan
→ Branch
→ Worktree
→ Code + Tests
→ Troubleshooting
→ Self Review
→ LOCAL_READY
```

`LOCAL_READY` 必须有 Branch/HEAD/Worktree 关联、分层测试和开发者自审证据；它不以 PR、CI 或
独立 Review 为前置，也不表示 Git 交付完成。

## 7. Git Delivery

在 `LOCAL_READY` 之后执行固定交付链：

```text
LOCAL_READY
→ Commit
→ Push
→ Draft PR
→ required CI
→ 独立 Reviewer Loop
→ READY_TO_MERGE
```

[Git Delivery Skill](../../.agents/skills/git-delivery/SKILL.md) 只负责精确 Issue Worktree 的 Commit、
检查和非 Force Push；[GitHub Delivery Skill](../../.agents/skills/github-delivery/SKILL.md) 通过
`github-cli` 创建或检查 Draft PR，并读取真实 required CI 与 Review 状态。两类 Provider 与每次动作
结果分开记录；工具、认证、目标或证据未配置时，能力返回 `NOT_CONFIGURED` 或 `BLOCKED`。

CI 失败必须走 Evidence → Reproduce → Root Cause → Fix → Local Verify → Commit → Push → CI Again。
`CHANGES_REQUESTED` 必须修复、测试、再次 Commit/Push、CI 和复审。新 SHA 会使旧 CI 与 Review
Evidence 失效。

`READY_TO_MERGE` 要求本地 Commit SHA、远端 Head SHA 和 PR Head SHA 一致，PR 关联正确，当前
required CI 全部 `PASS`，独立 Review `APPROVED` 且没有未解决阻塞项。该状态不等于 Merge 授权，
Agent 不执行 Merge 或自动合并；最终重要 Merge Approval 保留给人工。

## 8. Environment Promotion 与 Release

在人工 Merge 决定和已验证的默认分支 Commit 之后执行固定发布链：

```text
人工 Merge 与已验证默认分支 Commit
→ Build Once
→ 不可变 Artifact Digest
→ Daily Gate
→ Staging Gate
→ 本次 Production 人工批准
→ Production Gate
→ Health + Smoke + Technical Metrics + Error Rate + Business Result + Stability Window
→ RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

Daily、Staging 和 Production 必须使用同一 Artifact Digest；任何重建都开始新的推进链。环境只能逐级
推进，Production Approval 不能由历史批准、默认配置或 Agent 推断代替。Deploy 成功只是一项动作证据，
不能代替发布后验证；触发回滚条件时必须停止推进，执行获准回滚并验证恢复，Release 仍不得标为成功。

[Promotion Workflow](../../.agents/workflows/promotion.md)、
[Release Workflow](../../.agents/workflows/release.md) 和
[Environment Gates](../../.agents/policies/environment-gates.md) 定义该链路的推进条件。Provider 适配器只在
真实服务和平台信息齐备，并能验证端点、身份、目标、动作与 Evidence 后按具体 Provider 接入；不提前创建
通用、占位或模拟适配器。CLI 存在或部分认证可用都不足以证明能力已配置。

## 9. 能力与 Provider 状态的归属

本文档不记录任何 Provider、工具、认证、端点或环境的当前状态。按核心原则 10 与结构不变量 4，能力结论只能
由每次任务的 preflight Evidence 产生，判定规则见
[Provider Status](../../.agents/policies/provider-status.md)，环境 Gate 条件见
[Environment Gates](../../.agents/policies/environment-gates.md)。

本地协议就绪不表示任何真实 Build、部署、Production 验证或 Release 成功；未知一律记为 `UNKNOWN`，未配置
记为 `NOT_CONFIGURED`，不得虚构 `PASS`。
