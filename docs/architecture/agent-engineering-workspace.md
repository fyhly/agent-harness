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

## 5. 当前边界

当前只完成 Phase 1。

不得提前实现后续 Phase。
