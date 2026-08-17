# Agent Engineering Workspace 指令

## 运行模式

Phase 1–6 的协议框架已经完成，当前为长期运行模式。框架就绪不代表任何真实 Service、Provider、
PR、环境 Gate 或 Release 已成功；这些状态必须在每次任务中用当前 Evidence 验证。

始终从包含本文件的 Agent Harness Git 根目录启动 Codex。不要把 `repos/<service>/` 或
`worktrees/...` 单独作为 Codex 项目根；否则外层指令不一定进入当前 Instruction Chain。

## 开始任务

开始任何任务前：

1. 阅读 [`docs/architecture/agent-engineering-workspace.md`](docs/architecture/agent-engineering-workspace.md)、
   [`.agents/workflows/README.md`](.agents/workflows/README.md) 和 [`work/README.md`](work/README.md)。
2. 判断请求是只读任务还是实施任务；只读取与当前类型、阶段和目标有关的 Workflow、Policy、Template
   与 Skill，不为“完整”加载无关内容。
3. 检查用户是否引用了现有 Work Item；能够唯一对应时续接该对象，不能唯一对应时不得猜测或重复创建。
4. 在产生副作用前确认精确目标、允许范围、当前 Git 状态、Provider 状态和必要人工决定。

## 默认任务路由

### 只读任务

解释、审查、诊断、查询和状态报告默认只读。可以检查文件、Git、测试与 Provider Evidence，但除非用户
同时明确要求修改，否则不创建 Work Item、不改文件、不提交、不 Push，也不执行外部写动作。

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
→ Commit → Push → Draft PR → required CI → Independent Review
→ READY_TO_MERGE
→ 人工 Merge 决定
→ Build Once → Daily → Staging → 本次 Production 人工批准
→ Production 验证
→ RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

只执行请求实际需要且前置 Gate 已满足的阶段。没有发布范围时不创建 Release；没有真实请求与证据时不创建
示例或占位 Work Item。未知事实写 `UNKNOWN`，未配置能力写 `NOT_CONFIGURED`，需要用户决定时返回
`ASK_HUMAN` 且受影响流程保持 `BLOCKED`。

## 核心目录

- `.agents/`：Agent 的 Workflow、Policy、Role、Template 与 Skill。
- `docs/`：已验证的系统和工程知识。
- `work/`：真实 Work Item 及其 Issue、Plan、Decision、状态和 Release Evidence。
- `repos/`：真实 Service 独立 Git Repository 的只读基准视图，不直接开发。
- `worktrees/`：Issue 级实际开发区。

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

- Work Item 的身份和生命周期以 `status.yaml` 为准；目标、范围、Issue、Plan、Decision 和 Release
  分别以 [`work/README.md`](work/README.md) 指定的正式文件为准。
- 系统事实以 `docs/system/`、真实 Service 代码/测试和可复现 Evidence 共同验证；发现冲突时停止依赖旧结论，
  更新正式来源或返回 `BLOCKED`。
- Git、CI、Review、Artifact、环境和可观测状态以当前目标的真实命令或 Provider Evidence 为准；静态文档中的
  历史探测结果不能覆盖新 Evidence。
- `.codex-handoff/` 仅是历史实施交接材料，不是长期运行时 Source of Truth，不得提交到 Git，也不得作为
  新任务的当前状态依据。

## 开发与交付安全

- 固定隔离单位为 `Work Item → Issue → Plan → Branch → Worktree → PR`；实际开发只在
  `worktrees/<work-item-id>/<issue-id>-<service>/` 中进行。
- Worktree 创建、检查和清理使用
  [`issue-worktree`](.agents/skills/issue-worktree/SKILL.md)；Commit 与非 Force Push 使用
  [`git-delivery`](.agents/skills/git-delivery/SKILL.md)；GitHub PR、CI 和 Review 使用
  [`github-delivery`](.agents/skills/github-delivery/SKILL.md)。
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
