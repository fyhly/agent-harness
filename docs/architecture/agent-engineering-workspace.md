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

## 7. 当前边界

当前完成 Phase 3：系统知识与 Work Item 模型。

真实 Repo 与 Issue 级 Worktree、Git Delivery、环境推进仍属于 Phase 4～6，不在当前实现范围内。
