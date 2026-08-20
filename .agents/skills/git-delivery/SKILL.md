---
name: git-delivery
version: 2.0.0
description: 在固定 Issue Worktree 中检查状态、提交已暂存变更，并以非强制方式推送确定性 Branch
owner: agent-engineering-workspace
provider: git-cli
provider_required: true
side_effects: inspect 只读；commit 创建一个本地 Commit；push 设置匹配的 Upstream 并更新一个同名远端 Branch
---

# Git Delivery

在 `LOCAL_READY` 之后，先用本 Skill 创建本地 Commit SHA；该 SHA 通过 Independent Review 后才执行
确定性 Branch Push，再进入 required CI 与 Formal Testing。它不创建 PR / MR、不查询 CI，也不代表
交付完成或 `READY_TO_MERGE`。

## 调用

```text
python3 .agents/skills/git-delivery/scripts/git_delivery.py <inspect|commit|push> \
  --workspace-root <path> \
  --work-item <REQ-NNN|REQ-YYYYMMDD-slug|BUG-NNN|INC-NNN|DEBT-NNN|MAINT-NNN> \
  --issue <ISSUE-NNN-slug|ISSUE-YYYYMMDD-slug> \
  --service <lowercase-kebab-case|workspace> \
  [--message <commit-message>] \
  [--remote <remote-name>]
```

`commit` 必须提供非空 `--message`；`inspect` 和 `push` 的 `--remote` 默认为 `origin`。

## 输入契约

```yaml
inputs:
  action:
    type: enum(inspect, commit, push)
    required: true
    source: 调用方
    validation: 必须是三个已实现动作之一
    sensitive: false
  workspace_root:
    type: path
    required: true
    source: 调用方
    validation: 必须是包含 repos/ 与 worktrees/ 的现存目录，解析后为唯一文件系统边界
    sensitive: false
  work_item:
    type: string
    required: true
    source: Work Item
    validation: 新 Requirement 接受 ^REQ-[0-9]{8}-<slug>$；旧 Requirement 与其他四类保持既有序号格式
    sensitive: false
  issue:
    type: string
    required: true
    source: Issue
    validation: 接受旧 ^ISSUE-[0-9]{3,}-<slug>$ 与新 ^ISSUE-[0-9]{8}-<slug>$
    sensitive: false
  service:
    type: string
    required: true
    source: System Knowledge 或 Workspace protocol
    validation: 小写 kebab-case；保留值 workspace 表示外层 Workspace Repository
    sensitive: false
  message:
    type: string
    required: commit 为 true，其他动作为 false
    source: 调用方
    validation: 非空且不含 NUL；不由 Skill 猜测
    sensitive: false
  remote:
    type: string
    required: false
    source: 调用方或默认值 origin
    validation: 字母或数字开头，只含字母、数字、点、下划线和连字符
    sensitive: false
```

固定解析结果为：

```text
Repo:     repos/<service>/；service=workspace 时为 <workspace-root>/
Worktree: worktrees/<work-item>/<issue>-<service>/
Branch:   <type>/<issue-topic>
```

类型映射为 `REQ → feature`、`BUG → fix`、`INC → hotfix`、`DEBT → refactor`、
`MAINT → chore`。`issue-topic` 取 Issue ID 去掉 `ISSUE-<序号|YYYYMMDD>-` 后的 slug；日期/序号和目标
ID 不进入 Branch 名。`workspace` 因而使用同一 Commit 契约，不再保留 Bootstrap 原生 Git 例外。

## 动作契约

- `inspect`：解析唯一实际 Push Target，只读返回本地 HEAD、Upstream 配置及本地跟踪 SHA、真实远端
  Branch SHA、staged / unstaged / untracked 状态；错误 Upstream 或多个 Push URL 返回 `BLOCKED`。
- `commit`：只提交调用前已显式 staged 的变更。存在 unstaged、untracked、冲突或空 Index 时返回
  `BLOCKED`；成功后返回真实 Commit SHA。
- `push`：要求目标 Worktree clean，拒绝错误 Upstream、启用 Mirror 的 Remote，以及无法确认或等于
  目标 Branch 的远端默认分支；通过命令级负向选项关闭 all、tags、follow-tags、prune、delete、
  force、递归 Submodule、签名和 Push Option，只向唯一实际 Push Target 执行同名 Branch 的
  `--porcelain --set-upstream` Push。动作前后用 `ls-remote
  --refs` 比较真实 Ref 快照，再验证本地、Upstream 与目标 Branch SHA；额外 Branch 或 Tag 变化为
  `FAIL`，`refs/pull/**` 等 Provider 管理命名空间的变化只记录而不归因于客户端。相同 SHA 的重复 Push
  为幂等 `PASS`。

`commit` 或 `push` 命令返回非零或超时时仍必须尽力回读实际 HEAD、Remote 和 Upstream，按前后差异
填写 `changed_targets`；后置状态不完整时不得盲目重试或声称未产生副作用。

所有动作都先验证 Repo 基准 clean、Repo / Worktree / Branch / Git Worktree 登记关系一致。

## Master path guard

目标 Base 为 `master` 时，在 Commit 前执行：

```text
python3 .agents/skills/git-delivery/scripts/master_path_guard.py \
  --repository-root <issue-worktree> --target-branch master
```

Guard 检查当前 Index 的 tracked/staged 目标树；只允许 `work/README.md` 以及 requirements、bugs、incidents、
tech-debt、maintenance 五类目录的 `README.md`，其他 `work/` 路径返回 `BLOCKED`。非 `master` 目标直接
`PASS`，所以业务分支仍可跟踪真实 Work Item。目标 Base 未知时必须先确认，不得跳过 Guard 并声称安全。

## 输出契约

每次动作向标准输出写入一个 JSON 对象，至少包含：

```yaml
status: PASS | FAIL | BLOCKED | NOT_CONFIGURED
summary: 已验证的事实结果
changed_targets: 实际修改目标列表或空列表
evidence: 符合 Skill Contract 的证据列表
error: null 或包含 location、cause、fix 的对象
next_action: 有边界的下一动作或 null
details:
  repo: 解析后的 Repo
  worktree: 解析后的 Worktree
  branch: 确定性 Branch
  local_sha: 本地 Commit SHA
  upstream_sha: 本地 Upstream 跟踪 Ref SHA 或 null
  remote_sha: 真实远端 Branch SHA 或 null
  remote_default_branch: 已验证的远端默认分支或 null
  remote_target_fingerprint: 脱敏 Push Target 的稳定 SHA-256 指纹
  remote_target_fingerprint_after: Push 后重新解析的同类指纹或 null
  remote_target_branch_observations: 按前后 Target 指纹记录的目标 Branch SHA
  remote_ref_status: PRESENT 或 ABSENT
  remote_ref_changes: 动作前后变化的完整远端 Ref 列表或空列表
  non_branch_tag_ref_changes: Provider 管理或其他非 Branch/Tag 命名空间变化列表
  worktree_status: staged、unstaged 与 untracked 文件列表
```

`PASS` 只证明本次本地 Git 动作满足契约。调用方仍须用真实 Provider 完成 PR / MR、CI、独立
Review 和后续 Gate。

## 安全契约

- 只读取固定 Repo、Worktree 和 Git 元数据；`commit` 只更新确定性本地 Branch，`push` 只更新显式
  Remote 上的同名 Branch 及其匹配 Upstream。
- 拒绝路径穿越、符号链接越界、错误 Repo / Branch / Worktree 登记、dirty Repo 基准、错误 Upstream
  和不明确目标；实际 Push URL 必须唯一，读取与写入必须指向同一 Target；不直接修改
  `repos/<service>/` 内容。
- 只对移除凭据后的 Push Target 计算稳定 SHA-256 指纹，不输出 URL；Push 后重新解析 Remote，指纹
  变化或无法确认时返回 `FAIL` / `BLOCKED`，同时对前后两个已解析 Target 尽力回读目标 Branch SHA，
  不因 Remote 名相同遗漏实际写入目标。
- 不提供或执行 Amend、Merge、Rebase、History Rewrite、Force Push、Branch 删除、PR、CI 或部署。
  不使用 `--force`，也不以其他 Refspec 覆盖远端历史。
- `inspect` 无副作用；`push` 对同一 SHA 幂等；`commit` 成功后不得盲目重试。相同精确目标的写动作
  必须由调用方串行化。
- 失败时保留 Index、Worktree、Branch、Commit 和远端状态作为恢复入口，不自动 Reset 或删除。
  失败后回读实际状态并报告已观察到的副作用。回退已 Push 的 Commit、删除远端 Ref 或其他破坏性
  操作不属于本 Skill，必须另行授权。
- Remote URL、凭据、Token、密码和私钥不得写入输出；命令 Evidence 对可能的凭据做脱敏。

## Provider 与运行时

需要 Python 3.9+ 和本地 `git-cli`。Git CLI 缺失时返回 `NOT_CONFIGURED`；`inspect` / `push` 的
显式 Remote 未配置时也返回 `NOT_CONFIGURED`。认证、网络、远端拒绝或无法验证真实远端 Ref 时
返回 `BLOCKED` 或 `FAIL` 并保留脱敏命令 Evidence，不降级为虚构 `PASS`。

## 验收

```text
python3 .agents/skills/git-delivery/scripts/test_git_delivery.py
python3 .agents/skills/git-delivery/scripts/test_master_path_guard.py
```

验收仅在系统临时目录创建 disposable Repo、真实 linked Worktree 和本地 bare Remote；不写入实际
`repos/`、`worktrees/`，不模拟 PR / CI Provider。
