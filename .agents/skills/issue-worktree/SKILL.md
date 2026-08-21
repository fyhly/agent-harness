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
python3 .agents/skills/issue-worktree/scripts/worktree.py <create|inspect|cleanup|migrate-retired-binding> \
  --workspace-root <path> \
  --work-item <REQ-NNN|REQ-YYYYMMDD-slug|BUG-NNN|INC-NNN|DEBT-NNN|MAINT-NNN> \
  --issue <ISSUE-NNN-slug|ISSUE-YYYYMMDD-slug> \
  --target-kind <workspace|service> \
  [--service <lowercase-kebab-case>] \
  --base-branch <verified-branch> \
  --base-sha <full-commit-sha>
```

## 输入契约

```yaml
inputs:
  action:
    type: enum(create, inspect, cleanup, migrate-retired-binding)
    required: true
    source: 调用方
    validation: 必须是四个已实现动作之一；migration 需要 Human/Coordinator 显式发起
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
    validation: 日期型仅接受真实日历日 REQ-YYYYMMDD-slug；旧 Requirement 与其他四类仅接受序号格式
    sensitive: false
  issue:
    type: string
    required: true
    source: Issue
    validation: 日期型 Requirement 只搭配真实日期型 Issue；旧 Requirement 与其他四类只搭配旧序号 Issue
    sensitive: false
  target_kind:
    type: enum(workspace, service)
    required: true
    source: 调用方确认的交付目标
    validation: workspace 不接受 --service；service 必须提供 --service
    sensitive: false
  service:
    type: string
    required: target_kind=service 时
    source: System Knowledge
    validation: 小写 kebab-case；字面值 workspace 仍表示 repos/workspace，不表示外层 Workspace
    sensitive: false
  base_branch:
    type: string
    required: true
    source: 已验证创建基线
    validation: 必须是 Repo 内现存本地 Branch
    sensitive: false
  base_sha:
    type: full commit SHA
    required: true
    source: 已验证创建基线
    validation: 创建时 Base Branch 必须精确指向该 SHA；复用时绑定 Ref 必须仍指向该 SHA 且 SHA 是 HEAD 祖先
    sensitive: false
```

固定解析结果为：

```text
workspace: Repo=<workspace-root>/；Worktree=.../<issue>-workspace/
service:   Repo=repos/<service>/；Worktree=.../<issue>-<service>/
service ID workspace: Repo=repos/workspace/；Worktree=.../<issue>-service-workspace/
Branch:    <type>/<issue-topic>
Binding:   refs/dsh/issue-bases/<full-work-item-id>/<full-issue-id>/<branch>/<target-kind>/<target-id>/<base-branch>
```

类型映射为 `REQ → feature`、`BUG → feature`、`INC → feature`、`DEBT → feature`、
`MAINT → feature`。

Work Item、完整 Issue ID 和目标 ID 只决定 Worktree 路径与归属。Branch 的 `issue-topic` 取 Issue ID
去掉 `ISSUE-<序号|YYYYMMDD>-` 后的 slug；Work Item ID、Issue 序号/日期和目标 ID 不进入 Branch 名。
`workspace` 复用同一安全协议管理外层 Workspace Repository，不再使用原生 Git Bootstrap 例外。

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

- 只读取显式 `target_kind` 映射的目标 Repo 与 Git 元数据；只创建或移除固定 Worktree、映射 Branch 和
  namespaced Base Binding Ref。Branch 与 Binding Ref 在一次 `git update-ref --stdin` 事务中创建。
- `create` 从完整 Base SHA 创建，并把不可变完整 Work Item ID、完整 Issue ID、Branch、Target、Base Branch/SHA
  一起写入 identity-bound Ref；`create`/`inspect`/`cleanup`/`migrate-retired-binding` 均枚举同
  Branch/Target/Base 的 active 与 retired 完整身份 refs，任何 foreign Work Item/Issue owner 都 `BLOCKED`，过渡迁移
  不得创建第二身份；验证当前身份和原生 ancestry 后允许 Base Branch 正常前进。
- 所有 Git 命令清除 `GIT_REPLACE_REF_BASE`，设置 `GIT_NO_REPLACE_OBJECTS=1` 并使用原生
  `--no-replace-objects`；preflight 对任意 `refs/replace/**` 或非空 common-dir `info/grafts` 返回 `BLOCKED`。
- 目标 Repo 必须是具有真实 `.git/` 目录的独立、干净 Git 基准 Worktree；不得是 linked worktree、
  Submodule 或符号链接。
- `repos/`、`worktrees/`、Work Item 目录和目标路径解析后必须留在 Workspace 内；拒绝 `..`、
  绝对标识覆盖、路径碰撞和符号链接越界。
- `create` 与 `cleanup` 幂等；同一 Work Item、同一 Target 的不同 Issue 使用独立 Branch 和路径。
- `cleanup` 先检查 tracked、staged 与 untracked 变更；dirty 时返回 `BLOCKED`，从不使用 `--force` 或
  `worktree prune`。Identity-bound cleanup 保留 Branch，并在 remove 后要求 Branch HEAD 仍精确等于归档 HEAD；前进或
  缺失均 `FAIL` 并要求人工 reconciliation。旧 topic-only 绑定只能在请求 ID 推导的精确 clean registered Worktree 上
  原子转为包含完整 Work Item/Issue 的 `refs/dsh/retired-topic-bindings/**`，随后保持 `BLOCKED`，不得先移除 Worktree。
  retired marker（含 mixed identity+retired）始终阻塞 create/reuse/cleanup。Human/Coordinator 必须显式执行
  `migrate-retired-binding`：该动作验证精确 path/branch/base/HEAD 与 clean registration；常规状态必须无 legacy/identity/歧义，
  仅为兼容旧重试状态接受 Branch HEAD、exact identity 与请求 Base SHA 三者相等，加上 head/base 同为一个旧 SHA 的完整
  identityless retired pair，且该旧 SHA 必须是当前 HEAD 的祖先（允许相等）。随后以单一 `update-ref` CAS 事务只删除该 pair
  并保留当前 Branch/identity binding；否则 `BLOCKED`。路径已缺失时 identityless
  legacy 不得发起或认领成功；missing-target retry 只接受先前已证明的精确 identity binding。Branch 永不删除。
- 同一精确目标的写动作必须由调用方串行化；不同 Issue 可独立执行。`update-ref`、`worktree add/remove` 非零或
  超时时回读 Branch、active legacy binding、retired refs、worktree registration 与目标路径，在
  `changed_targets` 中逐项报告已观察副作用；命令非零即使副作用成功也返回 `FAIL`，由同参数 retry 收敛，不静默成功。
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
