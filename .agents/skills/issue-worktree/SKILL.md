---
name: issue-worktree
version: 2.0.0
description: 在固定 Workspace 路径中创建、检查或安全清理一个 Issue 级 Git Worktree
owner: agent-engineering-workspace
provider: git-cli
provider_required: true
side_effects: create 创建本地 Branch 和 Worktree；inspect 只读；cleanup 仅移除干净 Worktree 且保留 Branch
---

# Issue Worktree

## 适用范围

此 Skill 仅供 `target_type: service` 的 Issue 使用。调用方必须先确认
`target_type=service`；该目标下 `service` 输入为必填，并按下文解析已确认的 Service Repo
与 Service Worktree。

`target_type: workspace` 的 Issue 不调用本 Skill，不创建 Service Worktree，也不绑定 Service。
Workspace 目标应按 Workspace 的普通 Git Worktree 流程，从已验证的 `master` 基线分支建立隔离工作树；
本 Skill 不负责该流程。

## 调用

```text
python3 .agents/skills/issue-worktree/scripts/worktree.py <create|inspect|cleanup> \
  --workspace-root <path> \
  --work-item <REQ-NNN|BUG-NNN|INC-NNN|DEBT-NNN|MAINT-NNN> \
  --issue <ISSUE-NNN-lowercase-kebab-case-business-meaning> \
  --service <lowercase-kebab-case>
```

## 输入契约

```yaml
inputs:
  action:
    type: enum(create, inspect, cleanup)
    required: true
    source: 调用方
    validation: 必须是三个已实现动作之一
    sensitive: false
  workspace_root:
    type: path
    required: true
    source: 调用方
    validation: 必须是现存目录；解析后作为唯一文件系统边界
    sensitive: false
  work_item:
    type: string
    required: true
    source: Work Item
    validation: ^(REQ|BUG|INC|DEBT|MAINT)-[0-9]{3,}$
    sensitive: false
  issue:
    type: string
    required: true
    source: Issue
    validation: ^ISSUE-[0-9]{3,}-[a-z][a-z0-9]*(?:-[a-z0-9]+)*$
    sensitive: false
  service:
    type: string
    required: true
    source: System Knowledge 与真实 Repo
    validation: 小写 kebab-case，首字符为小写字母
    sensitive: false
```

固定解析结果为：

```text
Repo:     repos/<service>/
Worktree: worktrees/<work-item>/<issue>-<service>/
Branch:   <type>/<issue-topic>
```

类型映射为 `REQ → feature`、`BUG → feature`、`INC → feature`、`DEBT → feature`、
`MAINT → feature`。

Work Item、完整 Issue ID 和 Service ID 只决定 Worktree 路径与归属。Branch 的 `issue-topic` 直接取自
Issue ID 的语义后缀；Work Item ID、Issue 序号和 Service ID 不进入 Branch 名，也不接受重复主题输入。

## 输出契约

每次动作向标准输出写入一个 JSON 对象，至少包含：

```yaml
status: PASS | FAIL | BLOCKED | NOT_CONFIGURED
summary: 已验证的事实结果
changed_targets: 实际修改目标列表或空列表
evidence: 符合 Skill Contract 的证据列表
error: null 或包含 location、cause、fix 的对象
next_action: 有边界的下一动作或 null
details: 已解析的 Repo、Worktree、Branch、HEAD 与 clean 状态；不适用时为空对象
```

`PASS` 只代表本次 Worktree 动作成功，不单独代表 Development Ready 或
`LOCAL_READY`。调用方仍须执行代码、测试和开发者自审。

## 安全契约

- 只读取 `repos/<service>/` 和目标 Git 元数据；只创建或移除固定 Worktree、创建映射 Branch。
- `repos/<service>/` 必须是具有真实 `.git/` 目录的独立、干净 Git 基准 Worktree；不得是 linked
  worktree、Submodule 或符号链接。
- `repos/`、`worktrees/`、Work Item 目录和目标路径解析后必须留在 Workspace 内；拒绝 `..`、
  绝对标识覆盖、路径碰撞和符号链接越界。
- `create` 与 `cleanup` 幂等；同一 Work Item、同一 Service 的不同 Issue 使用独立 Branch 和路径。
- `cleanup` 先检查 tracked、staged 与 untracked 变更；dirty 时返回 `BLOCKED`，从不使用 `--force`，
  从不删除 Branch，也不运行覆盖面更大的 `worktree prune`。
- 同一精确目标的写动作必须由调用方串行化；不同 Issue 可独立执行。失败时保留 Branch/Worktree
  作为恢复入口，并在结构化错误中给出修复动作。
- 不触碰默认分支内容，不 Push，不创建 PR，不调用 CI/CD，不执行 Production 动作。

## Provider 与运行时

该 Skill 的必需 Provider 是本地 `git-cli`，不依赖网络或远端 Git 托管能力；同时需要 Python 3.9+。
Git CLI 不存在时返回 `NOT_CONFIGURED`，Repo 不存在、dirty 或不满足独立性时返回 `BLOCKED`，不会
伪造成功。Push、PR 和 CI Provider 不属于本 Skill。

## 验收

```text
python3 .agents/skills/issue-worktree/scripts/test_worktree.py
```

验收只在系统临时目录创建 disposable Git Repo/Worktree，不写入 Workspace 的 `repos/` 或
`worktrees/`。测试末尾输出真实的 Worktree 本地能力 `PASS` 证据；`LOCAL_READY` 仍由 Development
在代码、测试与开发者自审全部通过后判定。
