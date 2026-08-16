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

当前只完成 Phase 1：Framework Skeleton。

本阶段只固定目录结构与职责边界，不实现真实 Workflow、Skill、CI/CD 或部署能力。
