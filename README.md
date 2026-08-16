# Agent Engineering Workspace

这是一个面向 AI Agent 的 Multi-Repo Engineering Workspace。

目标是在保留各微服务独立 Git Repository 的前提下，为 Agent 提供统一的：

- 工程入口；
- 系统知识；
- Work Item 上下文；
- 独立开发空间。

## 核心目录

- `.agents/`：Agent 怎么工作。
- `docs/`：Agent 对系统知道什么。
- `work/`：Agent 当前要做什么。
- `repos/`：系统真实代码是什么。
- `worktrees/`：Agent 在哪里实际修改代码。

## 当前阶段

当前实现 Phase 4：Multi-Repo 与本地开发闭环。

`repos/` 定义独立 Git Repository 基准，`worktrees/` 定义 Issue 级 Branch/Worktree 隔离，
[Issue Worktree Skill](.agents/skills/issue-worktree/SKILL.md) 提供创建、检查和安全清理能力；
[Development Workflow](.agents/workflows/development.md) 以 Code + Tests、Troubleshooting 和开发者自审
推进到 `LOCAL_READY`。

Phase 4 只使用一次性（disposable）独立 Git Repository 验收安全与幂等行为，不 Clone 或修改正式业务 Repo，
也不将验收夹具写入系统知识。本阶段不创建真实 PR、不接 CI，Git Delivery 和环境推进仍由后续 Phase
接入；未配置能力不得标记为成功。
