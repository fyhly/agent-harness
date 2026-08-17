---
name: repository-onboarding
version: 1.0.0
description: 从最小 services.yaml 注册表安全接入、同步或检查 repos/<service> 独立 Git 基准 Repo
owner: agent-engineering-workspace
provider: git-cli
provider_required: true
side_effects: inspect 只读；sync 可 Clone 或 fast-forward 基准 Repo；onboard 可原子新增项目配置并同步 Repo
---

# Repository Onboarding

只在用户明确要求接入已有 Git Repo、同步已登记项目或检查项目基准时使用。本 Skill 不创建 Work Item，
不生成部署 Runbook，也不运行项目代码、构建、测试、Push、PR 或部署。

## 调用

```text
python3 .agents/skills/repository-onboarding/scripts/repository_onboarding.py onboard \
  --workspace-root <path> --service <lowercase-kebab-case> --repository <git-source>

python3 .agents/skills/repository-onboarding/scripts/repository_onboarding.py sync \
  --workspace-root <path> [--service <lowercase-kebab-case>]

python3 .agents/skills/repository-onboarding/scripts/repository_onboarding.py inspect \
  --workspace-root <path> [--service <lowercase-kebab-case>]
```

`onboard` 先只读验证 Remote HEAD，再在同一 Service 锁内新增或核对配置并同步。`sync` 未指定
`--service` 时按配置顺序同步全部项目；`inspect` 始终只读。

## 配置契约

唯一注册表为 `docs/system/services.yaml`，只接受以下最小格式：

```yaml
schema_version: 1
services:
  order-service: "git@github.com:example/order-service.git"
```

每项只有 `service → repository`。固定推导：

```text
Repo:               repos/<service>/
Deployment Runbook: docs/runbooks/<service>-deployment.md
Default Branch:     Remote HEAD
```

Runbook 路径只返回在 `details` 中；本 Skill 不创建或修改 Runbook。

外层 Harness `master` 是空的通用基线，业务分支固定为 `feature/<business-id>`。本 Skill 在读取或写入
Remote 前验证当前 Branch：不匹配该格式时，只允许对空注册表执行 `inspect` 或 `sync`；`onboard` 或非空
注册表必须返回 `BLOCKED`。业务身份由调用 Workflow 和用户确认，本 Skill 不根据 Service ID 猜测或创建
Branch。

## 输入契约

```yaml
inputs:
  action:
    type: enum(onboard, sync, inspect)
    required: true
    source: 调用方
    validation: 必须是三个已实现动作之一
    sensitive: false
  workspace_root:
    type: path
    required: true
    source: 调用方
    validation: 必须是包含 docs/system/services.yaml 与真实 repos/ 的现存 Workspace
    sensitive: false
  service:
    type: string
    required: onboard 为 true，sync/inspect 为 false
    source: 用户或 services.yaml
    validation: 小写 kebab-case，首字符为小写字母
    sensitive: false
  repository:
    type: Git URL 或绝对本地路径
    required: onboard 为 true，其他动作为 false
    source: 用户
    validation: 非空、无控制字符、无内嵌密码/Token；Remote HEAD 必须可验证
    sensitive: true
```

Repository 不写入标准输出、日志或 Evidence；只返回去除身份信息后的稳定 SHA-256 指纹。配置文件按用户
授权保存 Repository 字符串，但拒绝保存内嵌凭据。

## 动作契约

- `onboard`：Remote 预检通过后原子新增或核对一项配置，再调用同一同步逻辑；新配置对应的同步失败时，
  仅在配置仍等于本次写入值时回滚该项，并报告所有可观察副作用。
- `sync`：目标缺失时先 Clone 到 `repos/` 内临时目录，完整验证后原子落位；目标存在时要求独立 Git、
  Origin 匹配、clean 且当前分支等于 Remote HEAD，只 Fetch 该默认分支并执行 `--ff-only`。
- `inspect`：验证配置、固定路径、独立 `.git/`、Origin、默认分支、Local/Remote HEAD 和 clean 状态；
  不 Fetch、不写配置、不修改 Ref。

Origin 不匹配、dirty、local ahead、diverged、路径碰撞或符号链接返回 `BLOCKED`。同一来源重复接入、
已同步项目重复 `sync` 均为幂等 `PASS`。

## 输出契约

每次调用向标准输出写入一个 JSON 对象：

```yaml
status: PASS | FAIL | BLOCKED | NOT_CONFIGURED
summary: 已验证的事实结果
changed_targets: 实际修改目标列表或空列表
evidence: 符合 Skill Contract 的证据列表
error: null 或包含 location、cause、fix 的对象
next_action: 有边界的下一动作或 null
details:
  config: services.yaml 路径
  workspace_branch: 外层 Harness 当前 Branch
  services: 每项的 service、repo、runbook、脱敏 Remote 指纹、默认分支、Local/Remote SHA 与 clean 状态
```

`PASS` 只证明 Registry 与本地 Repo 基准满足本次动作，不表示项目可构建、可部署或任何环境 Gate 已通过。

## 安全契约

- 只写 `docs/system/services.yaml`、`repos/<service>/` 和该 Service 的本地 Git 元数据；拒绝 `..`、绝对
  Service 覆盖、符号链接越界、Submodule、linked worktree 和 Gitlink。
- 拒绝 detached HEAD；拒绝在不匹配 `feature/<business-id>` 的外层 Harness Branch 接入 Service，且拒绝
  这些分支上的任何非空 Service 注册表。分支验证发生在 Remote 探测和配置写入之前。
- 配置通过同目录临时文件、`fsync` 与 `os.replace` 原子写入；Clone 先落在本次创建的临时目录，失败只
  清理该临时目录。既有目标永不 Reset、Clean、Rebase、Force 或删除。
- 同一 Service 写动作使用跨进程锁；注册表修改另加全局锁，避免并发丢失更新。
- Fetch 后、fast-forward 后或异常退出前尽力回读 Ref、HEAD 和目标路径；未知副作用不得标记为未发生。
- 不接受或输出凭据，不递归 Submodule，不创建额外 Branch/Tag，不 Push，不执行发布或 Production 动作。

## Provider 与验收

需要 Python 3.9+、本地 `git-cli` 和可访问的 Git Remote。Git 缺失返回 `NOT_CONFIGURED`；认证、网络或
Remote HEAD 不可验证返回 `BLOCKED`；不降级为模拟成功。

```text
python3 .agents/skills/repository-onboarding/scripts/test_repository_onboarding.py
```

测试仅使用系统临时目录中的 disposable 工作区和本地 bare Remote，不触碰实际 `repos/`。
