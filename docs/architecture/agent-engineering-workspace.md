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

#### Work Item 记录的分支归属

`work/` 下的真实 Work Item 实例是任务上下文，不是通用协议，因此与 `services.yaml` 遵循同一规则：

| 分支 | `work/` 内容 |
| --- | --- |
| `master` | 只保留五个分类目录与各自 `README.md`，不含任何真实 Work Item 实例 |
| 工作分支 | 保存该任务的 Work Item、Issue、Plan、Decision 和 Release 记录 |

因此：

- Work Item 记录进版本控制（可 Review、有历史、可恢复），但**只在其工作分支上**；
- 合入 `master` 的分支不得包含 `work/` 下的实例文件。一条分支若同时含协议改动与 Work Item 记录，必须拆分：
  协议改动单独成分支合入 `master`，记录留在工作分支；
- 承载 Work Item 记录的工作分支**不可在合并后删除**——它是这些记录的唯一版本化位置。Issue 级开发分支在其
  改动合入 `master` 后可以删除，但承载记录的父分支必须保留。

同一理由适用于业务分支：`services.yaml` 映射与 Service Deployment Runbook 只在业务分支，不反向合入 `master`。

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
6. Workflow 的状态词表一致：`BLOCKED`、`ASK_HUMAN`、`FAIL`、`NOT_CONFIGURED`。该阶段结构上不可能触发的状态
   可以省略，但必须在该 Workflow 中说明为何不适用；额外状态同样必须在该 Workflow 中说明理由。
7. 通用交付链不把 Repository 强制路由到特定 Provider；Provider 由 `docs/system/services.yaml` 的实际来源
   与逐次 preflight 决定。
8. Workspace 顶层不出现被禁止的目录；`work/` 下不出现全局 `issues/`、`plans/`、`releases/`。
9. `master` 的 `work/` 只含五个分类目录与各自 `README.md`，不含任何真实 Work Item 实例（见 §3.1「Work Item
   记录的分支归属」）。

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

纯 Repository 接入是独立的 Workspace 基础能力，不创建 Work Item、Issue、Plan 或 Release；其配置、基准
视图和 Runbook 路由由 [`Repository Onboarding Workflow`](../../.agents/workflows/repository-onboarding.md)、
[`docs/system/README.md`](../system/README.md) 和 `docs/system/services.yaml` 定义。

Service 与 Workspace 是两类不同的执行目标：Service 目标使用已确认 Repository 的独立开发区；Workspace
目标面向外层 Agent Harness，不绑定 Service，使用从已验证 `master` 基线创建的 Issue Branch，不在
`repos/<service>/` 中实施。两类目标的隔离、Branch、Worktree、清理和任务外文件保护统一以
[`Delivery Safety`](../../.agents/policies/delivery-safety.md) 为准，具体 Worktree 动作按适用
[`Issue Worktree Skill`](../../.agents/skills/issue-worktree/SKILL.md) 路由。

阶段顺序、本地实现与 `LOCAL_READY` 的判定由适用 Workflow 定义；本架构只保留 Multi-Repo、Repository
边界和 Workspace/Service 隔离模型，不重复 Workflow 步骤或 Policy 条款。

## 7. Git Delivery

Git 交付是 `LOCAL_READY` 之后的独立边界，以当前提交、远端、PR/MR、CI、独立 Review 和
`READY_TO_MERGE` Evidence 形成可审阅结果。Commit/Push、PR/CI/Review 的顺序、范围、失败回路和
Provider 选择分别由 [`Delivery Safety`](../../.agents/policies/delivery-safety.md)、
[`Git Delivery Skill`](../../.agents/skills/git-delivery/SKILL.md) 与适用的
[`Review Workflow`](../../.agents/workflows/review.md) 定义。

交付 Provider 由 `docs/system/services.yaml` 的实际 Repository 来源和每次 preflight 决定，不由架构或
根入口固定为某个 Provider。`READY_TO_MERGE` 只是当前 SHA 的交付结果模型，不是 Merge 授权；人工 Merge
仍由当前任务中的明确人工决定完成。

## 8. Environment Promotion 与 Release

人工 Merge 和已验证默认分支 Commit 之后，发布使用一次构建产生的不可变 Artifact，并按 Daily、Staging、
Production 的环境边界逐级推进；Production 需要本次绑定范围的人工批准，发布后还需完成验证和稳定观察。
Artifact、环境、回滚和验证的具体准入条件分别由 [`Promotion Workflow`](../../.agents/workflows/promotion.md)、
[`Release Workflow`](../../.agents/workflows/release.md) 和 [`Environment Gates`](../../.agents/policies/environment-gates.md)
定义。本架构只保存不可变 Artifact、逐级环境和人工决策的系统边界，不保存某次 Provider、环境或发布状态。

## 9. 能力与 Provider 状态的归属

本文档不记录任何 Provider、工具、认证、端点或环境的当前状态。按核心原则 10 与结构不变量 4，能力结论只能
由每次任务的 preflight Evidence 产生，判定规则见
[Provider Status](../../.agents/policies/provider-status.md)，环境 Gate 条件见
[Environment Gates](../../.agents/policies/environment-gates.md)。

本地协议就绪不表示任何真实 Build、部署、Production 验证或 Release 成功；未知一律记为 `UNKNOWN`，未配置
记为 `NOT_CONFIGURED`，不得虚构 `PASS`。
