# Issue 工作树（Worktree）

`worktrees/` 保存 Agent 针对具体 Issue 创建的实际开发区。固定路径按 Issue 的唯一 Target 解析：

```text
workspace target: worktrees/<work-item-id>/<issue-id>-workspace/
service target:   worktrees/<work-item-id>/<issue-id>-<service>/
service ID workspace: worktrees/<work-item-id>/<issue-id>-service-workspace/
```

同一 Work Item、同一 Target 可以拥有多个 Issue；每个 Issue 使用独立 Branch 和 Worktree，不得复用开发区。
外层 Workspace 与名为 `workspace` 的 Service 是不同目标，必须由 `target_kind` 明确区分。

## 分支映射

| Work Item 类型 | 分支前缀 | 完整格式 |
| --- | --- | --- |
| Requirement | `feature/` | `feature/<issue-topic>` |
| Bug | `fix/` | `fix/<issue-topic>` |
| Incident | `hotfix/` | `hotfix/<issue-topic>` |
| Tech Debt | `refactor/` | `refactor/<issue-topic>` |
| Maintenance | `chore/` | `chore/<issue-topic>` |

新日期型 Requirement 的 `issue-topic` 取 `ISSUE-<YYYYMMDD>-<slug>` 中的 `<slug>`；Bug、Incident、
Tech Debt、Maintenance 和旧 Requirement 继续从 `ISSUE-<至少三位序号>-<slug>` 取 `<slug>`。Work Item
ID、Issue 日期/序号和 Target ID 只决定归属与路径，不进入 Branch 名。同一 Target 不得为不同 Issue 复用
同一语义后缀。

## 操作规则

1. 创建、检查和安全清理由 [Issue Worktree Skill](../.agents/skills/issue-worktree/SKILL.md) 执行；
   Service Target 的 `repos/<service>/` 仅为基准，不直接开发；Workspace Target 指向外层 Workspace Repository。
2. 相同输入重复创建必须幂等：目标已正确关联时返回现状，不建立重复 Worktree、Branch 或 Binding Ref。
3. 目标路径必须解析在 `worktrees/` 内；包含路径穿越或经符号链接越界时拒绝执行。
4. 清理默认拒绝有未提交变更（dirty）、未登记或关联不一致的 Worktree；只移除已确认安全的
   Worktree，禁止 `--force`，也不删除 Branch。
5. 外层 [`.gitignore`](../.gitignore) 忽略运行时 Worktree，只跟踪本说明文件。
