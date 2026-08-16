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

当前实现 Phase 5：Git Delivery。

`repos/` 定义独立 Git Repository 基准，`worktrees/` 定义 Issue 级 Branch/Worktree 隔离，
[Issue Worktree Skill](.agents/skills/issue-worktree/SKILL.md) 提供创建、检查和安全清理能力；
[Development Workflow](.agents/workflows/development.md) 以 Code + Tests、Troubleshooting 和开发者自审
推进到 `LOCAL_READY`。

Phase 5 由 [Git Delivery Skill](.agents/skills/git-delivery/SKILL.md) 完成本地 Commit 与安全 Push，
[GitHub Delivery Skill](.agents/skills/github-delivery/SKILL.md) 定义 Draft PR、真实 required CI、独立
Review 与 `READY_TO_MERGE` 门禁：

```text
LOCAL_READY → Commit → Push → Draft PR → required CI → Reviewer Loop → READY_TO_MERGE
```

当前机器未找到 `gh`，认证也无法验证，GitHub Provider 为 `NOT_CONFIGURED`，因此 PR、CI、Review 和
`READY_TO_MERGE` 链保持 `BLOCKED`，不得伪造成功。Phase 4 的一次性本地 bare Remote 只验证本地
Git Push 行为，不代表 GitHub、PR 或 CI 已配置。`READY_TO_MERGE` 不是 Merge 授权；Merge 始终由
人工明确决定。环境推进和 Production 仍属于 Phase 6。
