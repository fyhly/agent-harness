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

## 工作流与交付入口

`repos/` 定义独立 Git Repository 基准，`worktrees/` 定义 Issue 级 Branch/Worktree 隔离，
[Issue Worktree Skill](.agents/skills/issue-worktree/SKILL.md) 提供创建、检查和安全清理能力；
[Development Workflow](.agents/workflows/development.md) 以 Code + Tests、Troubleshooting 和开发者自审
推进到 `LOCAL_READY`。

[Git Delivery Skill](.agents/skills/git-delivery/SKILL.md) 从 guard 后冻结 Tree 创建本地 Commit，并在
Independent Review `APPROVED` 后安全 Push；[GitHub Delivery Skill](.agents/skills/github-delivery/SKILL.md)
只负责 Draft PR、真实 required CI/Review Evidence，[Testing Workflow](.agents/workflows/testing.md) 拥有 Formal
Testing 的选择、执行、判定与 Evidence；GitHub Delivery 只消费该 Evidence 参与 `READY_TO_MERGE` 门禁：

```text
LOCAL_READY → Local Verify → Commit SHA → Independent Review
→ Push → Draft PR → required CI → Formal Testing → READY_TO_MERGE
```

`READY_TO_MERGE` 不是 Merge 授权；Merge 始终由人工明确决定。实际交付 Provider、required CI 与 Reviewer
状态必须按当前 preflight 和 Evidence 验证，未知或未配置能力不得解释为成功。

[Promotion](.agents/workflows/promotion.md)、[Release](.agents/workflows/release.md) 与
[Environment Gates](.agents/policies/environment-gates.md) 的本地协议：

```text
人工 Merge 与已验证默认分支 Commit
→ Build Once → 同一 Artifact Digest
→ Daily → Staging
→ 本次 Production 人工批准
→ Production → 发布后验证与稳定观察窗
→ RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

真实 Build、部署或发布是否可执行，由每次任务按当前 Provider Evidence 与 Environment Gates 验证；未执行、
未知或空结果不得记录为 `PASS`。
