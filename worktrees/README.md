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
| Bug | `feature/` | `feature/<issue-topic>` |
| Incident | `feature/` | `feature/<issue-topic>` |
| Tech Debt | `feature/` | `feature/<issue-topic>` |
| Maintenance | `feature/` | `feature/<issue-topic>` |

五类 Work Item 的新建 Branch 前缀统一为 `feature/`。新日期型 Requirement 的 `issue-topic` 取
`ISSUE-<YYYYMMDD>-<slug>` 中的 `<slug>`；Bug、Incident、Tech Debt、Maintenance 和旧 Requirement 继续从
`ISSUE-<至少三位序号>-<slug>` 取 `<slug>`。Work Item ID、Issue 日期/序号和 Target ID 只决定归属与路径，
不进入 Branch 名。同一 Target 不得为不同 Issue 复用同一语义后缀。

## 操作规则

1. 创建、检查和安全清理由 [Issue Worktree Skill](../.agents/skills/issue-worktree/SKILL.md) 执行；
   Service Target 的 `repos/<service>/` 仅为基准，不直接开发；Workspace Target 指向外层 Workspace Repository。
2. 相同输入重复创建必须幂等；Binding Ref 必须同时包含完整 Work Item ID、完整 Issue ID、Branch、Target 和
   Base。不同 Work Item 即使 type/topic/target/base 相同也不得继承 Branch。
3. 目标路径必须解析在 `worktrees/` 内；包含路径穿越或经符号链接越界时拒绝执行。
4. 清理默认拒绝 dirty、未登记或关联不一致的 Worktree，禁止 `--force`。正常身份绑定保留 Branch，并验证
   remove 后 HEAD 未前进。旧 topic-only 绑定只能在精确 clean registered Worktree 上归档为完整 Work Item/Issue
   retired refs；retired/mixed 状态持续阻塞，须由 Human/Coordinator 显式执行 `migrate-retired-binding`，仅在精确
   身份、Worktree 和归档 HEAD 可证明时原子换成 identity binding 后再 cleanup。路径缺失不能发起 identityless
   retirement；Branch 永不删除。
5. 外层 [`.gitignore`](../.gitignore) 忽略运行时 Worktree，只跟踪本说明文件。
