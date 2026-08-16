# 系统知识（System Knowledge）

`docs/system/` 是系统事实的正式来源（Source of Truth），只记录可由证据（Evidence）支持的服务、依赖、环境和领域事实。仓库名称、目录名称和 Agent 推断均不能单独作为系统事实。

当前状态：

- `services.yaml` 与 `dependencies.yaml` 没有已确认记录；空列表不表示真实系统不存在服务或依赖。
- 环境推进顺序仅确认为 `Local → Daily → Staging → Production`。
- 环境 Provider 与 endpoint 尚未配置。
- `domains/` 尚无已确认领域文件。

## 文件职责

| 文件 | 正式事实范围 |
| --- | --- |
| `services.yaml` | 服务身份、Repository、职责和领域引用 |
| `dependencies.yaml` | 已确认的服务间依赖及方向 |
| `environments.yaml` | 环境顺序、Provider 状态和 endpoint |
| `domains/<domain-id>.md` | 单一业务领域的边界、职责和服务引用 |

三个 YAML 文件均使用 `schema_version: 1`。Schema 由本文定义，不依赖外部 Schema 文件、生成器或校验脚本。

## 证据（Evidence）契约

YAML 文件的顶层 `evidence` 是本文件内的证据目录。每条证据包含：

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `id` | string | 文件内唯一、稳定；供记录的 `evidence_refs` 引用 |
| `source_type` | string | `DOCUMENT`、`CODE`、`PROVIDER` 或 `HUMAN_CONFIRMATION` |
| `reference` | string | 可复查的文件路径、带版本引用、Provider 结果引用或决策记录 |
| `locator` | string | 精确到章节、符号、Commit、查询或结果标识 |
| `claim` | string | 该证据直接支持的事实，不扩大解释范围 |
| `observed_at` | string，可选 | 易变化来源的 ISO 8601 观察时间；静态版本化来源可省略 |

每个事实记录的 `evidence_refs` 必须非空，并且全部解析到同一文件的 `evidence[].id`。证据必须直接支持记录存在及其中所有非 `UNKNOWN` 事实；不得包含 Token、密码、私钥或其他秘密。推断、待办和未执行的命令不是证据。

## 字段契约

### `services.yaml`

顶层字段为 `schema_version`、`evidence` 和 `services`。`services` 中每条记录使用：

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `id` | string | 已确认且唯一的服务标识；其他文件只引用该值 |
| `name` | string 或 `UNKNOWN` | 已确认显示名称；不得由 Repository 名称推断 |
| `repository` | string 或 `UNKNOWN` | 已验证的 Workspace 相对路径或远端 Repository 引用 |
| `responsibilities` | string[] 或 `UNKNOWN` | 有证据的服务职责，不写推测内容 |
| `domain_refs` | string[] 或 `UNKNOWN` | `domains/<domain-id>.md` 的相对路径 |
| `evidence_refs` | string[] | 非空证据引用 |

没有足以确认服务身份的证据时，不创建占位服务记录。

### `dependencies.yaml`

顶层字段为 `schema_version`、`evidence` 和 `dependencies`。`dependencies` 中每条记录使用：

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `id` | string | 文件内唯一、稳定的依赖标识 |
| `source_service` | string | 依赖方，必须引用 `services[].id` |
| `target_service` | string | 被依赖方，必须引用 `services[].id` |
| `kind` | string 或 `UNKNOWN` | 已验证的调用、事件、数据或其他机制分类 |
| `description` | string 或 `UNKNOWN` | 依赖事实的精确说明 |
| `evidence_refs` | string[] | 非空证据引用 |

方向固定解释为 `source_service` 依赖 `target_service`。只有确认依赖存在且两端服务都可解析时才创建记录。

### `environments.yaml`

顶层字段为 `schema_version`、`evidence` 和 `environments`；`environments` 的数组顺序就是唯一推进顺序。每条记录使用：

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `id` | string | 稳定环境标识 |
| `name` | string | 已确认环境名称 |
| `provider_status` | string | `CONFIGURED`、`NOT_CONFIGURED` 或 `BLOCKED` |
| `provider` | string、`UNKNOWN` 或 null | `NOT_CONFIGURED` 时必须为 null |
| `endpoint` | string、`UNKNOWN` 或 null | `NOT_CONFIGURED` 时必须为 null；不得保存凭证 |
| `evidence_refs` | string[] | 非空证据引用 |

`BLOCKED` 表示能力已知存在，但受权限、凭据、网络、配额或 Provider 故障阻塞；其证据必须同时说明阻塞
原因和恢复条件。`CONFIGURED` 只表示当前动作所需能力已确认可用，不等于动作 `PASS`；缺少或未验证
必要配置时仍使用 `NOT_CONFIGURED`。

环境增加、删除、重命名或重排会改变已确认架构，必须先取得人工决策。

领域文件字段和格式见 [`domains/README.md`](domains/README.md)。

## `UNKNOWN`、null 与空列表

- `UNKNOWN` 表示字段适用且对应事实可能存在，但当前证据不足；必须使用字面量 `UNKNOWN`，不得用猜测值替代。
- null 表示字段按契约当前没有值，不等同于未知。当前环境的 `provider` 和 `endpoint` 因 `NOT_CONFIGURED` 使用 null。
- 顶层空列表表示注册表当前有零条证据支持的记录，不宣称真实世界不存在对应对象。
- 已有记录中的空列表表示已确认没有成员；若集合尚未确认，使用 `UNKNOWN`。
- 标识、依赖两端和证据引用不能使用 `UNKNOWN` 或 null；不足以确认时不创建该记录。

## 引用一致性

每次修改必须同时满足：

1. 同一注册表内的 `id` 唯一，所有 `evidence_refs` 可解析。
2. `dependencies` 的两端都存在于 `services.yaml`，不得用显示名称代替服务 ID。
3. `services[].domain_refs` 指向已存在领域文件，并与领域文件的服务引用双向一致。
4. 环境顺序严格为 `Local → Daily → Staging → Production`；未配置的 Provider 和 endpoint 不得写成 `PASS`、`CONFIGURED` 或虚构值。
5. Repository、Work Item 和长期文档引用服务时使用 `services[].id`；目标缺失时保留 `UNKNOWN` 或停止发布相关事实。

## 维护流程

1. 将新信息路由到已有正式事实来源，避免创建重复文档。
2. 找到可复查证据；与现有事实冲突时停止并 `ASK_HUMAN`，不静默覆盖。
3. 只更新证据能支持的最小事实；未确认字段按上述规则写 `UNKNOWN` 或 null。
4. 检查证据、服务、依赖、领域和环境的引用一致性。
5. 解析全部 YAML 并复核 diff；确认无秘密、无推断事实后再交付变更。
