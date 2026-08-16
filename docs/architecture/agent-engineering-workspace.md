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

## 4. 实施阶段

### Phase 1

建立完整骨架和最小文档。

### Phase 2

填充 Agent Protocol。

### Phase 3

填充 System Knowledge 和 Work Item Model。

### Phase 4

实现 Multi-Repo、Worktree 和本地开发闭环。

### Phase 5

接入 Git Delivery 和 CI。

### Phase 6

接入环境推进和生产验证。

## 5. Agent 协议

`.agents/` 按职责分为：

- Workflow：定义阶段、顺序和状态迁移；
- Policy：定义强制规则与推进 Gate；
- Role：定义职责、输入、输出和交接；
- Template：定义研发产物结构；
- Skill：定义具体能力的执行契约。

协议只描述可验证的推进条件。依赖外部 Provider 的动作在未配置时必须返回 `NOT_CONFIGURED` 或 `BLOCKED`，不得伪造成功。

## 6. 系统知识与 Work Item 模型

`docs/system/` 只保存有证据的系统事实：服务、依赖、环境和领域。没有真实证据时使用合法空结构或明确的 `UNKNOWN`、`NOT_CONFIGURED`，不得根据 Repo 名称猜测职责。

`work/` 只接受 Requirement、Bug、Incident、Tech Debt、Maintenance 五类 Work Item。Issue、Plan、Decision 和 Release 必须归属于具体父 Work Item，不建立全局集合。

文档维护优先更新已有正式来源（Source of Truth），并在变更后检查协议、架构、系统知识和 Work Item 引用的一致性。

## 7. Multi-Repo 与本地开发闭环

`repos/<service>/` 是服务的独立 Git Repository 基准，不是 Submodule，也不直接承载 Work Item
修改。没有用户提供的真实来源时不 Clone、不猜测服务事实。运行时 Repo 由外层 `.gitignore` 排除，
避免外层 Repository 收录嵌套 Repo 或 Gitlink。

实际开发按 `worktrees/<work-item-id>/<issue-id>-<service>/` 隔离。同一 Work Item、同一 Service
允许多个 Issue，各自使用类型映射的 Branch 和独立 Worktree。创建、检查和安全清理由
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

## 8. 当前边界

当前实现 Phase 4：Multi-Repo、Issue Worktree 与本地开发闭环。

本阶段只用一次性（disposable）独立 Git Repository 验收，不接入正式业务 Repo，不将验收夹具写入系统知识，
也不创建 PR 或接入 CI。Git Delivery 与环境推进仍属于 Phase 5～6，不在当前实现范围内。
