# Issue 工作树（Worktree）

`worktrees/` 保存 Agent 针对具体 Issue 创建的实际开发区。固定路径为：

```text
worktrees/<work-item-id>/<issue-id>-<service>/
```

同一 Work Item、同一 Service 可以拥有多个 Issue；每个 Issue 使用独立 Branch 和 Worktree，例如
`ISSUE-001-export-storyboard-order-service/` 与 `ISSUE-002-retry-sandbox-start-order-service/`，不得复用开发区。

## 分支映射

| Work Item 类型 | 分支前缀 | 完整格式 |
| --- | --- | --- |
| Requirement | `feature/` | `feature/<issue-topic>` |
| Bug | `feature/` | `feature/<issue-topic>` |
| Incident | `feature/` | `feature/<issue-topic>` |
| Tech Debt | `feature/` | `feature/<issue-topic>` |
| Maintenance | `feature/` | `feature/<issue-topic>` |

`issue-topic` 直接取自 Issue ID 的语义后缀。例如 `ISSUE-001-retry-sandbox-start` 对应
`feature/retry-sandbox-start`。Work Item ID、完整 Issue ID 和 Service ID 继续决定 Worktree 路径与归属；
Work Item ID、Issue 序号和 Service ID 不进入 Branch 名。同一 Service 不得为不同 Issue 复用同一语义后缀。

## 操作规则

1. 创建、检查和安全清理由 [Issue Worktree Skill](../.agents/skills/issue-worktree/SKILL.md) 执行；
   `repos/<service>/` 仅为基准，不直接开发。
2. 相同输入重复创建必须幂等：目标已正确关联时返回现状，不建立重复 Worktree 或 Branch。
3. 目标路径必须解析在 `worktrees/` 内；包含路径穿越或经符号链接越界时拒绝执行。
4. 清理默认拒绝有未提交变更（dirty）、未登记或关联不一致的 Worktree；只移除已确认安全的
   Worktree，禁止 `--force`，也不删除 Branch。
5. 外层 [`.gitignore`](../.gitignore) 忽略运行时 Worktree，只跟踪本说明文件。
