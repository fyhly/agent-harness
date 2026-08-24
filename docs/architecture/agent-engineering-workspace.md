# Agent Engineering Workspace 架构设计

## 1. 项目目标

建立一个统一的 Multi-Repo Agent Engineering Workspace。

Agent 从 Workspace 根目录工作，获得整个微服务系统的全局视角，同时保持各服务独立 Git Repository 边界。

## 2. 核心原则

1. Multi-Repo，不是 Monorepo。
2. 不使用 Git Submodule。
3. `repos/` 是真实代码基准视图。
4. `worktrees/` 是实际开发区。
5. `.agents/` 定义 Agent 怎么工作。
6. `docs/` 保存系统和工程知识。
7. `work/` 保存实际 Work Item。
8. 顶层结构保持稳定，不随意扩张。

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

## 4. Agent 协议

`.agents/` 按职责分为：

- Workflow：定义阶段、顺序和状态迁移；
- Policy：定义强制规则与推进 Gate；
- Role：定义职责、输入、输出和交接；
- Template：定义研发产物结构；
- Skill：定义具体能力的执行契约。

协议只描述可验证的推进条件。依赖外部 Provider 的动作在未配置时必须返回 `NOT_CONFIGURED` 或 `BLOCKED`，不得伪造成功。
Main Agent 在 Intake、Requirement Delivery 与 Planning 等实施前阶段可按相应 Role 契约撰写和协调正式产物，
不要求另设独立作者；一旦某 Issue 进入 Implementation Delivery，Main Agent 只承担 Coordinator，除编排/
调度状态记录外不得写代码、测试、协议、模板或实现所需文档，实际写入必须由唯一 Developer Owner 完成。

## 5. 系统知识与 Work Item 模型

`docs/system/services.yaml` 只保存 `<service>: <repository>` 的极简项目配置，驱动 `repos/` 本地物化；
路径、默认分支和部署 Runbook 路径均由该映射推导。依赖、环境和领域仍只保存有 Evidence 的系统事实。
没有真实证据时使用合法空结构或明确的 `UNKNOWN`、`NOT_CONFIGURED`，不得根据 Repo 名称猜测职责。
该配置按 Branch 隔离：`master` 固定为空 mapping，业务分支保存本业务的一个或多个 Service。

`work/` 只接受 Requirement、Bug、Incident、Tech Debt、Maintenance 五类 Work Item。新 Requirement 以
`REQ-<YYYYMMDD>-<slug>` 为权威模型，按 `Requirement → Solution → Milestone → Issue → Plan` 渐进创建，
从各对象 Markdown 读取状态且不预建 `status.yaml` 或空 `release/`；Bug、Incident、Tech Debt、Maintenance
和旧序号 Requirement 五个兼容家族保留既有 ID、状态来源和必需结构。所有 Issue、Plan、Decision 和 Release
都必须归属于具体父 Work Item，不建立全局集合。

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

实际开发按 `worktrees/<work-item-id>/<issue-id>-<target>/` 隔离。`target_kind=service` 指向
`repos/<service>/`，`target_kind=workspace` 指向 Workspace Repository 根；两者都使用确定性 Branch 与
独立 Worktree，不保留 Workspace 原生 Git 例外。同一 Work Item、同一目标允许多个 Issue，各自使用
`feature/<issue-topic>` Branch（五类前缀统一为 `feature/`）。新日期型 Requirement 从 `ISSUE-<YYYYMMDD>-<slug>` 取 `<slug>`；Bug、
Incident、Tech Debt、Maintenance 和旧 Requirement 从 `ISSUE-<至少三位序号>-<slug>` 取 `<slug>`。
Work Item ID、Issue 日期/序号和目标 ID 均不进入 Branch 名。

Issue Worktree 创建 Branch 时同时原子创建
`refs/dsh/issue-bases/<full-work-item-id>/<full-issue-id>/<branch>/<target-kind>/<target-id>/<base-branch>`
Binding Ref，把不可变完整 Work Item/Issue 身份、Base SHA、Branch 和 Target 固定为 create、inspect、commit
handoff、cleanup 与 guard 的共同事实来源。历史 topic-only Binding 的 create/复用/inspect/commit 均
`BLOCKED`；cleanup 只能在请求身份推导的精确 clean registered Worktree 上建立完整 Work Item/Issue retirement
archive，且保持阻塞。retired marker 优先于任何 identity ref；Human/Coordinator 必须显式执行
`migrate-retired-binding`，在机械验证 path/branch/base/HEAD/clean registration 后原子替换为 identity binding；
仅兼容当前 Branch HEAD、exact identity、请求 Base SHA 三者相等，旧式 identityless retired head/base pair 同为一个旧祖先
SHA（允许等于当前）的历史重试状态，并以 CAS 只删除该 pair、保留当前 Branch/identity。随后才可 cleanup。缺失路径
不能发起 identityless retirement，Branch 永不删除；不得猜测或继承。

创建、检查和安全清理由 [Issue Worktree Skill](../../.agents/skills/issue-worktree/SKILL.md) 完成；操作必须
幂等，拒绝路径或符号链接越界，有未提交变更（dirty）的 Worktree 默认不得清理，且不使用 `--force` 或
删除 Branch。Issue Worktree Skill 是 Branch/Binding 创建与 worktree registration reconciliation owner；
Git Delivery 是 Commit frozen-tree guard 与 Branch `update-ref` compare-and-swap owner。目标 Base 为
`master` 时，integrated guard 只允许 `work/README.md` 与五类目录 README 进入 exact committed Tree，
要求 `docs/system/services.yaml` 保留 generic schema 且 `services` 为精确空 mapping，并拒绝 tracked `docs/runbooks/*-deployment.md`；generic
README/provider docs 允许。业务分支可跟踪其 Work Item 实例，调用方不得另建手工 guard 或 `/work/*` ignore。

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
→ Local Verify
→ Commit SHA
→ Independent Review
→ Push
→ Draft PR
→ required CI
→ Formal Testing
→ READY_TO_MERGE
```

[Git Delivery Skill](../../.agents/skills/git-delivery/SKILL.md) 只负责精确 Issue Worktree 的 Commit、
检查和非 Force Push；[GitHub Delivery Skill](../../.agents/skills/github-delivery/SKILL.md) 通过
`github-cli` 创建或检查 Draft PR，并读取真实 required CI 与 Review 状态。两类 Provider 与每次动作
结果分开记录；工具、认证、目标或证据未配置时，能力返回 `NOT_CONFIGURED` 或 `BLOCKED`。Independent Review
`APPROVED` 后，Coordinator 通过 Git Delivery 把安全 Reviewer、当前精确 SHA、attempt 与非空 Evidence 写成
canonical JSON Git blob，并以 compare-and-swap 从 zero 创建由完整 Work Item/Issue/attempt/SHA 推导且经
`git check-ref-format` 验证的 local-only `refs/dsh/review-authorizations/**` authority ref；不接受调用方 ref 或文件路径。
Push 在任何 Remote 动作前必须验证 exact direct ref、blob 类型、canonical bytes 与全部字段；缺失、不匹配、非 blob
或旧 unrestricted 调用必须 `BLOCKED`。authority refs 至少保留到 local Push 完成并默认 append-only，不进入 Commit
Tree；Issue Markdown 只是非权威投影。该消费只执行本地契约校验，不提供密码学保证。

CI 失败必须走 Evidence → Reproduce → Root Cause → Fix → Local Verify → Commit SHA → Independent Review → Push → CI Again。
`CHANGES_REQUESTED` 必须修复、测试、再次 Commit、Independent Review、Push、CI 和复审。新 SHA 会使旧 CI 与 Review
Evidence 失效。

`READY_TO_MERGE` 要求本地 Commit SHA、远端 Head SHA 和 PR Head SHA 一致，PR 关联正确，当前
required CI 全部 `PASS`，独立 Review `APPROVED` 且没有未解决阻塞项，并且独立 Formal Testing 对同一
精确 SHA 有 `PASS` Evidence。GitHub Delivery 只能报告 Provider、CI 与 Review Evidence；缺少由 Testing
Workflow 按契约提供并核验的 Formal Testing Evidence 时，不得单独授予 `READY_TO_MERGE`。该状态不等于
Merge 授权，Agent 不执行 Merge 或自动合并；最终重要 Merge Approval 保留给人工。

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
[Environment Gates](../../.agents/policies/environment-gates.md) 当前只提供本地可验证的协议契约。
Provider 适配器只在真实服务和平台信息齐备，并能验证端点、身份、目标、动作与 Evidence 后按具体 Provider
接入；不提前创建通用、占位或模拟适配器。CLI 存在或部分认证可用都不足以证明能力已配置。

## 9. 当前边界

当前机器未找到 `gh`，认证也无法验证，因此 GitHub Provider 是 `NOT_CONFIGURED`，PR、required CI、Review 和
`READY_TO_MERGE` 链保持 `BLOCKED`。Disposable 本地 bare Remote 只验收本地 Git Push，
不能作为 GitHub 成功证据；没有人工 Merge 和已验证默认分支 Commit，也不能进入 Build Once。

本机虽可能存在部分相关 CLI 或认证子能力，但仓库没有真实服务、应用/流水线/环境端点、Artifact Digest、
日志/指标/链路追踪的可观测范围或数据库只读目标。Artifact、Build、Deployment、Environment Testing、
Observability 与 Database Read-only Provider 因此均为 `NOT_CONFIGURED`，Daily、Staging、Production Gate
均为 `BLOCKED`。
本地协议就绪不表示任何真实 Build、部署、Production 验证或 Release 成功；当前未执行
Production，也没有虚构 `PASS`。
