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

当前完成 Phase 3：系统知识与 Work Item 模型。

`docs/system/` 已提供可验证的系统事实结构，`work/` 已定义五类 Work Item 及其 Issue、Plan、Decision、Release 归属模型。当前没有虚构服务或示例 Work Item；Repo、Worktree、PR/CI 和环境 Provider 仍由后续 Phase 接入。
