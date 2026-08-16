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

当前完成 Phase 2：Agent Protocol。

`.agents/` 已定义 Workflow、Policy、Role、Template 与 Skill Contract；真实系统知识、Work Item、Repo、Worktree、PR/CI 和环境 Provider 仍由后续 Phase 实现。未配置的外部能力只能返回 `NOT_CONFIGURED` 或 `BLOCKED`。
