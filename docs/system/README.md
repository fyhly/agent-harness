# 系统知识（System Knowledge）

`docs/system/` 保存项目接入配置，以及有 Evidence 的依赖、环境和领域事实。Repository 名称、目录名称和
Agent 推断不能单独证明职责、依赖、领域或部署能力。

## 文件职责

| 文件 | 正式范围 |
| --- | --- |
| `services.yaml` | 驱动 `repos/` 同步的极简 Service ID → Repository 配置 |
| `dependencies.yaml` | 已确认的 Service 间依赖及方向 |
| `environments.yaml` | 环境顺序、Provider 状态和 endpoint |
| `domains/<domain-id>.md` | 单一业务领域的边界、职责和 Service 引用 |

三个 YAML 文件均使用 `schema_version: 1`。不新增 `projects.yaml`、`deployments.yaml` 或重复项目注册表。

## `services.yaml`

顶层只允许 `schema_version` 和 `services`：

```yaml
schema_version: 1
services:
  order-service: git@example.com:team/order-service.git
```

`services` 是 mapping：key 为唯一的小写 kebab-case Service ID，value 为用户确认且可验证的 Git
Repository 来源。不得保存内联 Token、密码、私钥或其他秘密。同一 Repository 不得映射到多个 Service ID。

注册表按外层 Harness Branch 隔离。`master` 只维护通用规则，必须保持 `services: {}`；具体 Service 只写入
从已验证 `master` 创建的 `feature/<business-id>` 业务分支。同一业务分支可以登记该业务的多个 Service，
不增加业务名、Branch 或本地路径等重复配置字段。

以下值不进入配置：

| 值 | 固定来源 |
| --- | --- |
| 本地路径 | `repos/<service>/` |
| 默认分支 | Git Remote HEAD |
| 当前 Commit | 目标 Repository 的当前 Git Evidence |
| 部署 Runbook | `docs/runbooks/<service>-deployment.md` |

只通过 [Repository Onboarding Workflow](../../.agents/workflows/repository-onboarding.md) 新增、核对或同步
Service 配置。配置写入表示期望接入状态，不等于 Clone、构建、测试或部署已经成功。

## Evidence 契约

`dependencies.yaml` 与 `environments.yaml` 的顶层 `evidence` 是各自文件内的证据目录。每条证据包含：

| 字段 | 规则 |
| --- | --- |
| `id` | 文件内唯一、稳定，供 `evidence_refs` 引用 |
| `source_type` | `DOCUMENT`、`CODE`、`PROVIDER` 或 `HUMAN_CONFIRMATION` |
| `reference` | 可复查的文件、版本、Provider 结果或决策记录 |
| `locator` | 精确章节、符号、Commit、查询或结果标识 |
| `claim` | 证据直接支持的事实，不扩大解释范围 |
| `observed_at` | 易变化来源的 ISO 8601 观察时间；静态来源可省略 |

证据不得包含秘密。推断、待办和未执行的命令不是 Evidence。

## `dependencies.yaml`

顶层字段为 `schema_version`、`evidence` 和 `dependencies`。每条依赖包含：

| 字段 | 规则 |
| --- | --- |
| `id` | 文件内唯一、稳定的依赖标识 |
| `source_service` | 依赖方，必须引用 `services.yaml` 的 mapping key |
| `target_service` | 被依赖方，必须引用 `services.yaml` 的 mapping key |
| `kind` | 已验证的调用、事件、数据或其他机制分类；未知写 `UNKNOWN` |
| `description` | 依赖事实的精确说明；未知写 `UNKNOWN` |
| `evidence_refs` | 非空且全部解析到本文件的 `evidence[].id` |

方向固定为 `source_service` 依赖 `target_service`。只有两端都已配置且 Evidence 能确认关系时才创建记录。

## `environments.yaml`

顶层字段为 `schema_version`、`evidence` 和 `environments`；数组顺序是唯一推进顺序。每条记录包含 `id`、
`name`、`provider_status`、`provider`、`endpoint` 和非空 `evidence_refs`。

`provider_status` 只能是 `CONFIGURED`、`NOT_CONFIGURED` 或 `BLOCKED`。`NOT_CONFIGURED` 时 provider 与
endpoint 必须为 null；`CONFIGURED` 只表示允许尝试动作，不代表动作 `PASS`。环境增加、删除、重命名或
重排会改变架构，必须先取得人工决定。

## 引用与维护

1. `services` key 唯一，Repository 来源无重复且不含秘密。
2. `dependencies` 两端和领域文件中的 Service 引用都必须解析到 `services` mapping key。
3. 环境顺序固定为 `Local → Daily → Staging → Production`；未配置 Provider 不得写成 `PASS`。
4. 新 Evidence 与现有事实冲突时停止并 `ASK_HUMAN`，不静默覆盖。
5. 修改后解析全部 YAML、检查引用与 diff；空 mapping 或空列表只表示当前无已登记事实。
