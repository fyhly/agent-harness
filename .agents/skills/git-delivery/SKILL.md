---
name: git-delivery
version: 2.0.0
description: 在固定 Issue Worktree 中检查状态、提交已暂存变更，并以非强制方式推送确定性 Branch
owner: agent-engineering-workspace
provider: git-cli
provider_required: true
side_effects: inspect 只读；commit 创建本地 Commit；authorize-review 写入 canonical Git blob 并以 CAS 创建 local-only authority ref；push 设置匹配 Upstream 并更新同名远端 Branch
---

# Git Delivery

在 `LOCAL_READY` 之后，先用本 Skill 创建本地 Commit SHA；该 SHA 通过 Independent Review 后才执行
确定性 Branch Push，再进入 required CI 与 Formal Testing。它不创建 PR / MR、不查询 CI，也不代表
交付完成或 `READY_TO_MERGE`。

## 调用

```text
python3 .agents/skills/git-delivery/scripts/git_delivery.py <inspect|commit|authorize-review|push> \
  --workspace-root <path> \
  --work-item <REQ-NNN|REQ-YYYYMMDD-slug|BUG-NNN|INC-NNN|DEBT-NNN|MAINT-NNN> \
  --issue <ISSUE-NNN-slug|ISSUE-YYYYMMDD-slug> \
  --target-kind <workspace|service> \
  [--service <lowercase-kebab-case>] \
  --base-branch <verified-branch> \
  --base-sha <full-commit-sha> \
  [--message <commit-message>] \
  [--remote <remote-name>] \
  [--reviewer <identity> --reviewed-sha <full-head-sha> \
   --review-attempt <positive-integer> --review-evidence <nonblank-reference> ...]
```

`commit` 必须提供非空 `--message`；`inspect` 和 `push` 的 `--remote` 默认为 `origin`。

## 输入契约

```yaml
inputs:
  action:
    type: enum(inspect, commit, authorize-review, push)
    required: true
    source: 调用方
    validation: 必须是四个已实现动作之一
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
    validation: 日期型仅接受真实日历日 Requirement；旧 Requirement 与其他四类只接受序号格式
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
    source: 已验证交付目标
    validation: workspace 不接受 --service；service 必须提供 --service
    sensitive: false
  service:
    type: string
    required: target_kind=service 时
    source: System Knowledge
    validation: 小写 kebab-case；字面值 workspace 仍映射 repos/workspace
    sensitive: false
  base_branch:
    type: string
    required: true
    source: Issue Worktree Evidence
    validation: 必须是绑定 Ref 中的精确 Base Branch
    sensitive: false
  base_sha:
    type: full commit SHA
    required: true
    source: Issue Worktree Evidence
    validation: 必须匹配绑定 Ref，且是当前 Issue HEAD 祖先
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
  review_authorization:
    type: reviewer + reviewed SHA + attempt + one-or-more evidence references
    required: authorize-review 为全部字段；push 仅要求 review-attempt
    source: Coordinator 在 Independent Review APPROVED 后提交；authority ref 不接受调用方输入
    validation: reviewer 匹配安全 identity 字符集；reviewed SHA 等于当前 HEAD；attempt 为正整数；evidence 每项非空；push 从已验证身份、当前 HEAD 与 attempt 推导并验证 exact authority ref/blob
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

类型映射为 `REQ → feature`、`BUG → fix`、`INC → hotfix`、`DEBT → refactor`、
`MAINT → chore`。`issue-topic` 取 Issue ID 去掉 `ISSUE-<序号|YYYYMMDD>-` 后的 slug；日期/序号和目标
ID 不进入 Branch 名。`workspace` 因而使用同一 Commit 契约，不再保留 Bootstrap 原生 Git 例外。

## 动作契约

- `inspect`：无需 Review authorization 的只读 preflight；解析唯一实际 Push Target，只读返回本地 HEAD、Upstream
  配置及本地跟踪 SHA、真实远端 Branch SHA、staged / unstaged / untracked 状态；错误 Upstream 或多个 Push URL
  返回 `BLOCKED`。它允许 Remote 读取，但不执行 Push、配置写入或任何 Remote 写入，`changed_targets` 恒为空。
- `commit`：以 `git write-tree` 冻结调用前显式 staged Tree，内置调用 master path guard 验证同一 Tree，
  再用 `git commit-tree` 创建单父 Commit，并以带旧 HEAD 的 `git update-ref` compare-and-swap 原子推进
  Branch。存在 unstaged、untracked、冲突或空 Index 时 `BLOCKED`；冻结后 Index 改变不能改变 Commit Tree。
  Workspace `master` 的冻结 Tree 还必须保留 generic schema 与精确空 `services: {}`，并拒绝任何 tracked
  `docs/runbooks/*-deployment.md`；generic README/provider docs 允许。
- `authorize-review`：由 Coordinator 在独立 Review 明确 `APPROVED` 后调用。Git Delivery 只从已校验的完整
  Work Item ID、完整 Issue ID、正整数 attempt 与当前精确 SHA 推导
  `refs/dsh/review-authorizations/<work-item>/<issue>/attempt-<attempt>/<sha>`，并用 `git check-ref-format` 验证；
  不接受 caller-supplied ref 或文件路径。授权内容是固定 schema/owner、非空安全 Reviewer identity、`APPROVED`、
  精确身份、SHA、attempt 与至少一条非空 Evidence 的 canonical UTF-8 JSON（sorted keys、紧凑 separators、单个尾随
  newline）。先计算 blob ID；相同 ref 已直接指向 byte-equivalent canonical blob 时幂等 `PASS`，不同内容
  `BLOCKED` 且不覆盖。新授权用 `hash-object -w` 写入 blob，再以 zero old object ID 的 `update-ref` compare-and-swap
  从不存在状态创建 direct authority ref。CAS 返回非零或超时后仍回读 exact ref、对象类型与 canonical bytes：只有
  observed ref 精确指向预期 blob 才调和为 `PASS`；缺失或竞争者内容冲突均如实失败并报告 observed ref。
- `push`：在该动作触达任何 Remote 读取或写入前，仅从已验证身份、当前 HEAD 与显式 `--review-attempt` 推导
  exact authority ref，确认它是 direct ref、直接指向 Git blob，并以严格 UTF-8、raw canonical byte equality 和
  精确 JSON scalar/container 类型验证全部字段；不枚举 authorization namespace。attempt 仅是同一 SHA 上等价
  `APPROVED` 审计记录的选择器，不使同 SHA 的其他已批准 attempt 失效；只有新 Commit/SHA 使旧授权失效。
  缺失、非 canonical、字段不匹配或旧 SHA 均 `BLOCKED`，且不进行 Remote access。校验是本地流程契约，不提供密码学保证。随后要求目标 Worktree clean，拒绝错误 Upstream、启用 Mirror 的
  Remote，以及无法确认或等于目标 Branch 的远端默认分支；preflight 只接受 local/file、scp-like/ssh、http、https transport，并按精确
  Issue Worktree 的原生 `git -C` 语义解析 local、relative 与 file URL，经 realpath 冻结 canonical Target。
  所有 literal Target transport 命令使用与源 Repo 相同、经 `rev-parse --show-object-format` 验证的 sha1/sha256
  disposable bare Git dir、0600 local/global config、禁用 system config，并通过当前 Repo object directory 的
  只读 alternate 获取待推对象；未知或不支持的 object format 返回 `BLOCKED`。隔离 transport 不继承
  `credential.helper`、proxy、TLS 或 `core.sshCommand` 的 system/global/local 配置及对应环境覆盖，也不读取
  `url.*.insteadOf` / `pushInsteadOf`；依赖这些配置的访问会明确失败，绝不回退到原 Repo transport 配置。
  scp-like Target 严格限制为 `[user@]host:path`，拒绝额外 `@`、空或歧义 identity/host、以 `-` 开头的
  identity/host 及控制字符；保留 relative/absolute path 语义。`ls-remote` 与 `push` 在 Git 支持的位置均以
  `--` 终止选项。命令级负向选项关闭 all、tags、follow-tags、prune、delete、force、递归 Submodule、签名和
  Push Option，只向该冻结 URL 执行同名 Branch 的 `--porcelain` Push，不再以可变 Remote 名作为写目标。
  动作后重新解析 Remote 指纹，
  并用 `ls-remote --refs` 分别回读冻结 Target 与任何替换 Target；Target 被替换时整体 `FAIL`，替换 Target
  只读且不得收到写入。URL Push 成功且 Target 未变时，如 Upstream 未建立，则只配置原 Remote 名与同名
  Tracking Branch，并以 compare-and-swap 同步已验证 SHA 后回读；Remote URL 不写入 Branch 配置。额外
  Branch 或 Tag 变化为 `FAIL`，`refs/pull/**` 等 Provider 管理命名空间的变化只记录而不归因于客户端。
  相同 SHA 的重复 Push 为幂等 `PASS`。

`commit` 或 `push` 命令返回非零或超时时仍必须尽力回读实际 HEAD、Remote 和 Upstream，按前后差异
填写 `changed_targets`；后置状态不完整时不得盲目重试或声称未产生副作用。

所有动作都先验证 canonical Repo 顶层、Worktree 顶层、common-dir、Branch、Worktree 登记关系、完整 Base
SHA、namespaced Binding Ref 与 ancestry，并拒绝任何 `refs/replace/**`、非空 `info/grafts` 以及同
Branch/Target/Base 的 foreign Work Item/Issue identity refs；所有 Git 命令清除 `GIT_REPLACE_REF_BASE`，同时使用
`GIT_NO_REPLACE_OBJECTS=1` 和原生 `--no-replace-objects`，不信任环境注入的 Git 路径或配置变量。

## Local authority ref 生命周期与恢复

Git Delivery 独占 authority blob/ref 的创建与消费；Coordinator 只通过 `authorize-review` 提交已完成 Review
的字段。authority ref 至少保留到对应 local Push 完成，默认继续 append-only 保留供本机审计，不由 `push`、
Worktree cleanup 或普通重试删除。`refs/dsh/review-authorizations/**` 是 local-only Git ref namespace，不进入
Index/Commit Tree，也不依赖 Work Item 目录名；Issue Markdown 只能投影 Reviewer/verdict/SHA/attempt/Evidence，
不是 Push 授权来源。新 SHA 推导的新 ref 使旧 SHA 授权失效；同 SHA 的多个 `APPROVED` attempt 是等价
审计记录，`push --review-attempt` 只显式选择其中一条，所有 ref 均继续保留。

若创建命令失败或 existing ref 冲突/损坏，先保留并核对 exact ref 与其 object；不得覆盖。只有人工确认来源后，
才可删除冲突 ref，再用相同 Review Evidence 重新执行 `authorize-review`。Git common-dir 丢失、迁移到另一 clone，
或 authority refs/objects 未随本地 Git 元数据保留时，必须重新取得当前 SHA 的独立 Review 授权，不能从 Markdown
重建成功结论。

## Master path guard

`commit` 总是在 `write-tree` 后内置调用 Guard，并将 exact Tree SHA 与已验证的 Repository/Worktree、
`target_kind`/`target_id`、Issue Branch、Base Branch/SHA 一并传入。Guard 重新验证 canonical Git Context 与
Binding Ref，只有已验证 `target_kind=workspace` 且 `base_branch=master` 时应用 `work/` 限制。

Guard 以 `git ls-tree -r -z <tree> -- work` 检查 exact Tree 的 mode/type/path；只允许 `work/README.md`
以及 requirements、bugs、incidents、tech-debt、maintenance 五类目录 mode `100644` 的普通 blob `README.md`。白名单路径
若为 executable blob、symlink、gitlink 或非 blob，以及其他 `work/` 路径（包括特殊字符路径及 rename 进入的实例）均返回 `BLOCKED`。独立 CLI 仅用于诊断；Git Delivery 不依赖调用方先跑
Guard，因此不存在 guard 后再 stage 的窗口。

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
  target_kind: workspace 或 service
  target_id: workspace 或 Service ID
  base_branch: 绑定 Base Branch
  base_sha: 绑定的完整 Base SHA
  frozen_tree: commit 时 guard 与 commit 共用的 exact Tree SHA
  local_sha: 本地 Commit SHA
  review_authorization_ref: authorize-review/push 验证的 exact local-only authority ref
  review_authorization_blob: authority ref 直接指向的 canonical JSON blob ID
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

`commit PASS` 只产生可审查的本地 SHA；必须先 Independent Review，再允许 `push`，随后才创建 PR / MR、
运行 required CI 与 Formal Testing。

## 安全契约

- 只读取固定 Repo、Worktree 和 Git 元数据；`commit` 只更新确定性本地 Branch，`push` 只更新显式
  Remote 上的同名 Branch 及其匹配 Upstream。
- 拒绝路径穿越、符号链接越界、错误 Repo / Branch / Worktree 登记、dirty Repo 基准、错误 Upstream
  和不明确目标；实际 Push URL 必须唯一，写入只使用 preflight 冻结 Target；不直接修改
  `repos/<service>/` 内容。
- 只允许 local/file、scp-like/ssh、http、https transport；其他 scheme 返回 `BLOCKED`。拒绝任何 query、
  fragment、URL password、HTTP(S) userinfo 与 percent-encoded userinfo；先形成不含凭据的 canonical Target，
  再对精确 scheme/identity/host/port/path 计算 SHA-256。SSH/scp username 是非秘密 Target identity，因此同 host/path 的
  不同 username 指纹不同。日志、JSON 和异常
  不输出 URL 或秘密，只输出指纹。Push 后重新解析 Remote，指纹变化或无法确认时返回 `FAIL` / `BLOCKED`，
  同时分别回读冻结 Target 与替换 Target 的目标 Branch SHA；替换 Target 永远只读，不因 Remote 名相同把
  写入重定向过去。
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
