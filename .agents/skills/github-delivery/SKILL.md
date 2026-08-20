---
name: github-delivery
version: 1.0.0
description: 用于从 LOCAL_READY 推进 GitHub 交付；通过 GitHub CLI 创建或检查 Draft PR，并验证 required CI、Review 与 READY_TO_MERGE 门禁
owner: agent-engineering-workspace
provider: github-cli
provider_required: true
side_effects: create-draft-pr 创建 GitHub Draft PR；其余动作只读；不 Merge、不 Force Push、不修改 Branch
---

# GitHub Delivery

## 动作

```text
preflight
create-draft-pr
inspect-pr
required-ci-status
review-status
ready-to-merge
```

动作顺序固定为：

```text
preflight
→ create-draft-pr / inspect-pr
→ required-ci-status
→ review-status
→ ready-to-merge
```

调用方必须先用 [Git Delivery](../git-delivery/SKILL.md) 创建并检查本地 Commit SHA，由独立 Reviewer
对该 SHA `APPROVED`，再用 Git Delivery Push 同一 SHA。随后本 Skill 才创建/检查 PR 和 required CI；
`review-status` 仅核验 Provider 上同一 SHA 的 Review Gate，不能替代 Push 前 Independent Review。该 Skill
不执行 `git commit`、`git push`、`gh pr merge`、`gh pr ready` 或任何部署动作。

## 输入契约

```yaml
inputs:
  action:
    type: enum(preflight, create-draft-pr, inspect-pr, required-ci-status, review-status, ready-to-merge)
    required: true
    source: 调用 Workflow
    validation: 必须是六个已定义动作之一
    sensitive: false
  repository:
    type: string
    required: true
    source: 已核对的 GitHub Remote
    validation: 必须解析为精确的 HOST/OWNER/REPO，且与本地 Remote 一致
    sensitive: false
  repository_root:
    type: path
    required: true
    source: Issue Worktree
    validation: 必须是目标独立 Git Repository 的现存 Worktree
    sensitive: false
  head_branch:
    type: string
    required: true
    source: Issue 与本地 Git
    validation: 必须等于当前 Branch 和已 Push 的远端 Branch，不得是默认分支
    sensitive: false
  base_branch:
    type: string
    required: true
    source: 用户、Issue 或已验证的远端默认分支
    validation: 必须是目标 Repository 中现存且明确的 Branch
    sensitive: false
  local_head_sha:
    type: git-sha
    required: true
    source: 本地 Git
    validation: 必须等于 repository_root 当前 HEAD 的完整 Commit SHA
    sensitive: false
  issue:
    type: id-and-reference
    required: true
    source: Work Item
    validation: 必须是当前父 Work Item 下的精确 Issue ID 与文件引用
    sensitive: false
  pull_request:
    type: number-or-url
    required: false
    source: GitHub create-draft-pr 结果或 Issue
    validation: inspect-pr 及后续动作必需，且必须属于 repository 与 head/base
    sensitive: false
  title:
    type: string
    required: false
    source: Issue
    validation: create-draft-pr 必需且非空
    sensitive: false
  body_file:
    type: path
    required: false
    source: 调用方
    validation: create-draft-pr 必需；必须位于精确 Issue 或 Worktree 授权边界内，是普通非符号链接文件；UTF-8 LF 正文须包含变更、原因、影响、验证、风险，以及精确 Issue ID 和文件引用，不得含秘密
    sensitive: false
  implementation_identities:
    type: string-list
    required: false
    source: Issue、PR 与 Commit Evidence
    validation: review-status 和 ready-to-merge 必需；必须是已核对的实现者及 Commit Author GitHub Login，非空且去重
    sensitive: false
  independent_reviewer:
    type: string
    required: false
    source: Issue 与 Review Workflow
    validation: review-status 和 ready-to-merge 必需；必须是已确认 GitHub Login，且不在 implementation_identities 中
    sensitive: false
  formal_testing_evidence:
    type: evidence-reference
    required: false
    source: Testing Workflow
    validation: ready-to-merge 必需；必须可追溯到独立 Tester 对 local_head_sha 同一精确 SHA 的 Formal Testing PASS，且测试范围、执行者、时间、命令或 Provider、退出状态和 Evidence 位置完整
    sensitive: false
```

缺少条件输入、目标不一致或无法证明关联时返回 `BLOCKED`，不得猜测 Repository、Branch、PR 或
required checks。认证信息只能由 `gh` 自身读取，不作为输入或 Evidence 返回。

## Provider 预检

每个动作都必须在副作用前重新通过 `preflight`：

1. `gh` 可执行且版本可读；不存在时 Provider 为 `NOT_CONFIGURED`。
2. `gh auth status --active --hostname <host>` 成功；未登录为 `NOT_CONFIGURED`，已知凭据失效、权限或
   网络故障为 `BLOCKED`。
3. `gh repo view` 能读取目标 Repository，返回的完整名称、Host 和默认分支与已核对输入一致。
4. 本地 Repository、Remote、当前 Branch、`local_head_sha`、远端 Head Branch 与远端 Head SHA
   均可验证，且远端 SHA 等于 `local_head_sha`；否则不创建或判定 PR。
5. `base_branch` 在同一目标 Repository 中存在，Head 与 Base 不同；目标仍有歧义时返回 `BLOCKED`。

`CONFIGURED` 只允许尝试动作，不代表动作 `PASS`。预检不得输出 Token、认证 Header 或秘密环境变量。

## PR 动作

### `create-draft-pr`

仅在 preflight `PASS` 且 Commit/Push Evidence 完整时创建 Draft PR。任何副作用前必须确认
`body_file` 及祖先路径位于精确 Issue 或 Worktree 授权边界内，不经过符号链接，并以拒绝符号链接的
方式只打开一次普通文件；读取并验证同一份 UTF-8 LF 字节快照，记录脱敏摘要。缺少精确 Issue ID、
文件引用或必需正文时返回 `BLOCKED`，不得先创建再修正文。先检查相同 Head/Base 是否已有 Open PR：
已有时不重复创建，转为 `inspect-pr`；关联冲突时返回 `BLOCKED`。

创建命令必须显式传入 Repository、Head、Base 和标题，并使用 `gh pr create --draft --body-file -`，
从标准输入发送上述已验证快照；禁止再次按路径读取正文，避免校验与发布之间的 TOCTOU 替换。

创建后必须用 `gh pr view --json` 回读 `body` 与其他字段，验证 Repository、编号、URL、`OPEN`、
`isDraft=true`、回读正文与已发送快照逐字节一致、正文中的精确 Issue ID 和文件引用、Head、Base 和
`headRefOid=local_head_sha` 后才能 `PASS`。命令退出成功但回读不一致时返回 `FAIL`。

`gh pr create` 返回非零或超时时也必须按精确 Repository、Head 和 Base 做只读后置查询。若副作用前
确认不存在匹配 PR、后置查询却发现一个新 Open PR，必须回读其 URL、`body`、Draft 状态和 Head SHA，
把 URL 写入 `changed_targets` 并返回 `FAIL`；不得因 CLI 失败遗漏已创建 PR，也不得盲目重试。若无法
完成后置查询则返回 `BLOCKED`，下一动作固定为先执行 `inspect-pr`；只有后置查询可信且确认无新 PR
时才能报告未观察到创建副作用。

### `inspect-pr`

使用 `gh pr view --json` 读取并记录 PR 编号、URL、`body`、状态、Draft 状态、Head/Base、Head SHA、
required check 汇总、Review Decision 和 Merge 状态。只在 PR 与精确 Repository、Head、Base、
`local_head_sha` 全部一致，且正文包含输入中的精确 Issue ID 和文件引用时 `PASS`；已有 PR 缺少关联或
关联冲突时返回 `BLOCKED`，不得继续 Gate 或自动改写正文。

## CI 与 Review

### `required-ci-status`

使用 `gh pr checks <pull_request> --required` 获取本次 PR Head SHA 的真实 required checks。所有必需
检查构成非空集合、均已结束且结果为 `success` / `pass` 时才返回 `PASS`；失败、取消或超时返回
`FAIL`，pending 返回 `BLOCKED`。required checks 集合为空、无法确认集合、结果为 skipping、neutral
或 unknown，或结果不属于当前 Head SHA 时一律返回 `BLOCKED`；不得把“未配置”“无结果”或 Skip
解释为通过。

`gh pr checks` 的结果本身不包含 Head SHA，因此必须在读取 checks 前后分别用 `gh pr view --json
headRefOid` 取快照。两个快照必须相同且等于 `local_head_sha`；读取期间 Head 变化、任一快照缺失或无法
关联精确 PR 时返回 `BLOCKED`，不得使用这次 checks 结果。

CI `FAIL` 必须交给 [Troubleshooting](../../workflows/troubleshooting.md)：

```text
Evidence → Reproduce → Root Cause → Fix → Local Verify → Commit SHA → Independent Review → Push → CI Again
```

Fix 完成本地验证后仍须通过 Git Delivery 产生新 Commit，并先完成该 SHA 的 Independent Review 再 Push。新 Push 后旧 SHA 的 CI Evidence
立即失效，必须重新 `inspect-pr` 和 `required-ci-status`。

### `review-status`

先用 `gh pr view --json headRefOid,reviewDecision,latestReviews,reviewRequests` 读取 Head SHA、Review
Decision、最新 Review 和待处理 Review 请求；再用只读 `gh api graphql` 分别按独立游标完整分页读取
该 PR 的 `reviews` 与 `reviewThreads`：

```text
reviews.nodes { id state author { login } commit { oid } submittedAt }
reviewThreads.nodes { id isResolved isOutdated }
pageInfo { hasNextPage endCursor }
```

两个集合都必须持续请求至各自 `hasNextPage=false`。读取完成后再次用 `gh pr view --json
headRefOid,reviewDecision` 取快照；前后 Head 必须相同且等于 `local_head_sha`。前后 Provider
`reviewDecision` 都必须为 `APPROVED`；任一为 `CHANGES_REQUESTED` 时返回 `FAIL`，任一为
`REVIEW_REQUIRED`、null 或 unknown 时返回 `BLOCKED`。`isOutdated=true` 只表示代码位置已过期，
不等于已解决；任何 `isResolved=false` 的线程都保持阻塞。

Review 状态必须按 `submittedAt` 对每位 Reviewer 独立排序。`COMMENTED` 不改变决定；以该 Reviewer
最新一条 `APPROVED`、`CHANGES_REQUESTED` 或 Provider 明确返回的 `DISMISSED` 为有效决定。有效
决定为 `CHANGES_REQUESTED` 时返回 `FAIL`，即使它来自旧 SHA 也不能只因 Head 已变化而忽略；只有
同一 Reviewer 后续 `APPROVED` 或 Provider 明确 `DISMISSED` 才解除该阻塞，另一人的批准不能代替。

只有 Provider 整体 Review Decision 已满足上述门禁，且 `independent_reviewer` 不在已核对的
`implementation_identities` 中、其有效决定为
`APPROVED`、该 Review 的 `commit.oid` 明确等于当前 `headRefOid`，同时所有 Reviewer 均无有效
`CHANGES_REQUESTED`、所有线程已解决且没有待复审修复时才返回 `PASS`。实现者自审、身份不明、
旧 SHA 的批准、普通 Comment 或 Repository 是否启用自动废弃旧批准的设置都不能代替当前 SHA 的
独立批准。

GraphQL 权限不足、响应字段缺失、游标异常、Head 在读取期间变化，或 Reviews / Threads 任一集合
无法完整读取时返回 `BLOCKED`；禁止只读第一页、忽略未解决线程，或仅凭 `reviewDecision` 推断完整
Review 状态。

`CHANGES_REQUESTED` 返回 `FAIL` 并进入 Development → Local Verify → Commit → Independent Review；
批准新 SHA 后再 Push → CI → Formal Testing，并重新核验 Provider Review Gate。

## `READY_TO_MERGE` 门禁

`ready-to-merge` 是只读聚合检查。以下证据必须同时针对同一 Repository、PR 与 Head SHA：

- 本地 Commit SHA、远端 Head SHA 和 PR `headRefOid` 三者相同；
- PR 为 `OPEN`，且与精确 Head/Base 和 Issue 关联；
- 所有真实 required CI 为 `PASS`；
- 独立 Review 为 `APPROVED`，且没有未解决阻塞项或过期证据；
- `formal_testing_evidence` 由 Testing Workflow 提供，并已核验为独立 Tester 对同一精确 SHA 的 Formal
  Testing `PASS`；
- Provider 状态为 `CONFIGURED`，上述 GitHub 动作结果各自为 `PASS`。

本 Skill 可直接报告的只是 GitHub Provider、PR、CI 与 Review Evidence；它不能以这些 Evidence 单独授予
`READY_TO_MERGE`。只有调用方提供的 Formal Testing Evidence 满足上述契约并通过本动作核验时，聚合检查才
可输出工作区状态 `READY_TO_MERGE`。它不是 GitHub Merge、`gh pr ready`、自动合并或人工批准，也不授权执行
这些动作。Merge 始终由人工明确决定；缺少任一条件时 Gate 为 `BLOCKED` 或 `FAIL`。

## 输出与 Evidence

每次调用返回符合 [Skill Contract](../skill-contract.md) 的结构：

```yaml
status: PASS | FAIL | BLOCKED | NOT_CONFIGURED
summary: 只描述本次已验证结果
changed_targets: Draft PR URL 列表或空列表
evidence:
  - type: command-output | provider-result | testing-result
    source: gh、GitHub 或 Testing Workflow
    timestamp: ISO-8601-with-timezone
    reference: Repository、PR/Check/Review 标识、Formal Testing Evidence 引用或脱敏命令摘要
    summary: 该证据对应的 Repository、Head SHA、动作与结果
error: null 或包含 location、cause、fix 的对象
next_action: 一个不绕过 Gate 的恢复或后续动作
details:
  provider_status: CONFIGURED | NOT_CONFIGURED | BLOCKED
  action_result: PASS | FAIL | BLOCKED | NOT_CONFIGURED
  repository: HOST/OWNER/REPO
  pull_request: number-or-url-or-null
  body_snapshot_sha256: sha256-or-null
  local_head_sha: full-sha
  remote_head_sha: full-sha-or-null
  pr_head_sha: full-sha-or-null
  required_ci: pass | fail | pending | unknown
  review: approved | changes_requested | pending | unknown
  independent_reviewer: github-login-or-null
  review_commit_sha: full-sha-or-null
  formal_testing: pass | fail | blocked | unknown
  formal_testing_commit_sha: full-sha-or-null
  head_sha_before: full-sha-or-null
  head_sha_after: full-sha-or-null
  gate: READY_TO_MERGE | BLOCKED | null
```

Evidence 至少保留命令、退出状态、必要的脱敏输出、时间，以及 GitHub 返回的 Repository、PR URL/
编号、Check URL/名称和 Reviewer/Review 标识。不得保存 Token 或完整认证输出。

## 安全契约

- 副作用仅限为已 Push 的精确 Head/Base 创建 Draft PR；检查和 Gate 均只读且应可重复执行。
- 禁止 Force Push、Merge、自动合并、删除 Branch、关闭 PR、修改默认分支或覆盖远端历史。
- 禁止让 `gh pr create` 隐式 Push 或 Fork；远端 Head 与 SHA 未预先验证时不调用。
- Mixed Worktree、未授权范围、Head/Base/PR 关联冲突或证据不完整时返回 `BLOCKED`。
- 新 Commit、Push、PR Head 变化或 Review 修复会使旧 CI/Review/Gate Evidence 失效。
- 同一 Head/Base 的创建动作必须串行化；失败时保留现有 PR 和 Branch，不自动重试有副作用动作。
- `gh` 不存在、未认证或 Repository 不可验证时不降级为模拟结果、网页猜测或本地 bare Remote 成功。

## 官方命令语义

- [`gh auth status`](https://cli.github.com/manual/gh_auth_status)
- [`gh repo view`](https://cli.github.com/manual/gh_repo_view)
- [`gh pr create`](https://cli.github.com/manual/gh_pr_create)
- [`gh pr view`](https://cli.github.com/manual/gh_pr_view) 与
  [`gh pr checks`](https://cli.github.com/manual/gh_pr_checks)
- [`gh api`](https://cli.github.com/manual/gh_api)

## 当前 Provider 状态

本地预检未找到 `gh` 可执行文件，因此 `github-cli` 为 `NOT_CONFIGURED`。认证、目标
Repository 的 GitHub 可访问性、Draft PR、required CI 和 Review 均未验证；本 Skill 当前不得返回
这些动作的 `PASS`，GitHub 交付链保持 `BLOCKED`。
