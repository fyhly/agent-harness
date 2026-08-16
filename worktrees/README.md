# Issue 工作树（Worktree）

`worktrees/` 保存 Agent 针对具体 Issue 创建的实际开发区。固定路径为：

```text
worktrees/<work-item-id>/<issue-id>-<service>/
```

同一 Work Item、同一 Service 可以拥有多个 Issue；每个 Issue 使用独立 Branch 和 Worktree，例如
`ISSUE-001-order-service/` 与 `ISSUE-002-order-service/`，不得复用开发区。

## 分支映射

| Work Item 类型 | 分支前缀 | 完整格式 |
| --- | --- | --- |
| Requirement | `feature/` | `feature/<work-item-id>-<issue-id>-<service>` |
| Bug | `fix/` | `fix/<work-item-id>-<issue-id>-<service>` |
| Incident | `hotfix/` | `hotfix/<work-item-id>-<issue-id>-<service>` |
| Tech Debt | `refactor/` | `refactor/<work-item-id>-<issue-id>-<service>` |
| Maintenance | `chore/` | `chore/<work-item-id>-<issue-id>-<service>` |

## 操作规则

1. 创建、检查和安全清理由 [Issue Worktree Skill](../.agents/skills/issue-worktree/SKILL.md) 执行；
   `repos/<service>/` 仅为基准，不直接开发。
2. 相同输入重复创建必须幂等：目标已正确关联时返回现状，不建立重复 Worktree 或 Branch。
3. 目标路径必须解析在 `worktrees/` 内；包含路径穿越或经符号链接越界时拒绝执行。
4. 清理默认拒绝有未提交变更（dirty）、未登记或关联不一致的 Worktree；只移除已确认安全的
   Worktree，禁止 `--force`，也不删除 Branch。
5. 外层 [`.gitignore`](../.gitignore) 忽略运行时 Worktree，只跟踪本说明文件。
