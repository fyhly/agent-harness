# Repository Onboarding

## 目的

把用户确认的已有 Git Repository 登记为极简配置，同步为 `repos/<service>/` 的独立、干净基准视图，
并基于可信 Evidence 生成该 Service 的部署 Runbook。

这是 Workspace 基础操作，不是业务或代码变更。纯接入不经过 Intake，也不创建 Work Item、Issue、Plan、
Branch、Worktree、PR 或 Release。

## 触发条件

同时满足以下条件时使用本 Workflow：

1. 用户明确要求“接入已有 Repository”或“新增已有项目”；
2. 用户提供或确认唯一的 Service ID 与 Repository 来源；
3. 请求不包含项目代码修改、需求实现或真实部署动作。

若请求同时要求修改代码，先完成接入；接入 `PASS` 后，再把变更请求交给
[Intake](intake.md)。

## 唯一配置与推导值

项目配置唯一来自 [`docs/system/services.yaml`](../../docs/system/services.yaml)：

```yaml
schema_version: 1
services:
  order-service: git@example.com:team/order-service.git
```

只配置 `<service>: <repository>`。其余值固定推导：

| 值 | 推导规则 |
| --- | --- |
| 本地路径 | `repos/<service>/` |
| 默认分支 | Repository 的 Remote HEAD |
| 部署 Runbook | `docs/runbooks/<service>-deployment.md` |

配置与具体 Service Runbook 属于当前业务分支。`master` 是通用基线，必须保持 `services: {}`，且只保留
Runbook 目录说明。业务分支固定命名为 `feature/<business-id>`，其中 `business-id` 是用户确认的小写
kebab-case 业务含义。

## 流程

### 1. Preflight

1. 完整读取 [Repository Onboarding Skill](../skills/repository-onboarding/SKILL.md)。
2. 读取外层 Harness 当前 Branch；按 [Delivery Safety](../policies/delivery-safety.md) 核对分支与目标范围；若不匹配
   `feature/<business-id>`，先从当前已验证的远程 `master` 创建或切换到用户确认的业务分支。业务身份不明确时按
   [Human Decision](../policies/human-decision.md) 返回 `ASK_HUMAN`，不得用 Service ID 猜测。
3. 验证 Service ID 是小写 kebab-case，Repository 是可验证 Git 来源且不含内联凭据或秘密；按
   [Provider Status](../policies/provider-status.md) 对 Git、认证与 Remote 能力逐次 preflight。
4. 检查 `services.yaml`、目标路径、同一 Repository 的重复映射、外层 Git 状态与认证能力。
5. 同一 Service 与同一 Repository 是幂等续接；同名不同源、同源不同名或现有路径冲突返回
   `ASK_HUMAN`，流程保持 `BLOCKED`。

Repository Onboarding Skill 在任何写动作前再次验证 Branch：不匹配 `feature/<business-id>` 时，
`onboard` 或非空 Service 配置必须返回 `BLOCKED`，不得先探测 Remote 或修改配置。

### 2. 登记并同步 Repository

1. 调用 Repository Onboarding Skill 的 `onboard` 动作；它在 `services` mapping 中原子登记用户确认的
   `<service>: <repository>` 并按配置同步目标；按 [Delivery Safety](../policies/delivery-safety.md) 保持原子登记、同步
   和失败回滚，不得增加路径、默认分支、Provider 或其他字段。
2. 目标不存在时安全 Clone；目标存在时只允许匹配 Origin、干净、未分叉的默认分支 fast-forward。
3. 禁止 `reset --hard`、`clean -fd`、rebase、Force、覆盖现有目录、Submodule 或 Gitlink。
4. 新项目同步失败时按 Skill 契约安全回滚本次新增 mapping；既有配置保持原状。返回 `BLOCKED` 并报告实际
   副作用，后续可在恢复认证或网络后幂等重试；不得伪造 Repo 已接入。

### 3. 检查基准视图

确认以下 Evidence 同时成立：

- `repos/<service>/` 是独立 Git Repository，且不是符号链接、Submodule 或外层 Gitlink；
- `origin` 与 `services.yaml` 配置一致；
- 当前 Branch 是 Remote HEAD 指向的默认分支；
- Local HEAD 与远端默认分支 HEAD 一致；
- 工作树干净。

任何一项不成立都返回 `BLOCKED`，不修改项目文件来制造通过。

### 4. 生成部署 Runbook

按以下顺序只读发现部署方式：

```text
项目内已有部署文件与文档
→ 已知 Provider 的当前只读查询 Evidence
→ 用户明确确认
```

将确认后的稳定操作方法写入
[`docs/runbooks/<service>-deployment.md`](../../docs/runbooks/README.md)，固定包含：

1. 项目与目标；
2. 环境与流水线；
3. 部署步骤；
4. 部署后验证；
5. 回滚与人工边界。

环境域名必须按以下顺序只读发现，不得用 Service ID 猜测应用名或域名：

```text
项目内部署文件或用户确认的应用名
→ Aone 应用环境映射
→ Normandy app-env 与 uni-connect
→ Normandy domain、VIP、证书记录补查
```

按 Daily、Staging、Production 记录所有状态成功的域名绑定及 Evidence 来源。VIP 查询为空不能单独证明没有
域名；只有上述适用来源均无记录时才写 `NOT_CONFIGURED`，不得创建占位域名。依赖域名的 Health 或 Smoke
验证保持 `BLOCKED`，直到该环境出现真实域名或另有已验证 Endpoint。

不运行这些命令，不安装依赖，不执行构建、测试、PR 或部署。若 Evidence 不能支持完整部署方式，不创建
或补写占位 Runbook，整体 Onboarding 返回 `BLOCKED`；已有文件保持原状。

### 5. Inspect 与完成

调用 Repository Onboarding Skill 的 `inspect` 动作再次只读检查配置与 Repo 基准，再由 Workflow 检查
Runbook。只有三者一致且 Runbook 五部分均由可信 Evidence 支持时返回 `PASS`。

## 输出

输出不得包含 Token、密码、私钥、认证 Header 或含凭据的 Repository URL。至少报告：

```text
status
service
repository_fingerprint
path
default_branch
head_sha
runbook
evidence
```

## 状态

| 状态 | 含义 |
| --- | --- |
| `PASS` | 配置、Repo 基准与完整部署 Runbook 均已验证一致 |
| `BLOCKED` | 来源、认证、路径、Git 状态或部署 Evidence 不完整，不能完成接入 |
| `ASK_HUMAN` | Service/Repository 冲突或部署方式存在多个合理解释，需要用户决定 |
| `FAIL` | 已尝试的安全动作异常失败，Evidence 已保留且没有伪造完成状态 |
| `NOT_CONFIGURED` | 必需外部能力未配置；能力返回该状态，相关动作保持 `BLOCKED` |

Repository 接入 `PASS` 只表示基准项目与稳定部署说明已接入，不表示项目已构建、测试、交付或部署成功。
