# 外部能力状态（Provider Status）

## 目的

统一描述 Git、CI、Artifact、Build、Deployment、Environment Testing、Observability（Logs、Metrics、
Tracing）和 Database Read-only 等外部能力的真实状态，并把能力 preflight 与每次动作结果分开，防止
把配置、未执行或未知报告为成功。

## 能力状态

| 状态 | 含义 | 对 Workflow 的影响 |
| --- | --- | --- |
| `CONFIGURED` | 已确认本次动作所需 Provider、endpoint、身份和能力可用 | 允许尝试动作，不代表动作成功 |
| `NOT_CONFIGURED` | 未提供或未验证必要配置 | 不执行动作；依赖它的 Workflow 为 `BLOCKED` |
| `BLOCKED` | 已知存在权限、凭据、网络、配额或 Provider 故障 | 不继续依赖动作；记录证据和恢复条件 |

不得仅凭配置文件存在、命令可用或过去成功标记 `CONFIGURED`；必须对当前目标重新确认所需能力。未知
信息按 `NOT_CONFIGURED` 处理，不得推断 Provider、endpoint、身份或命令。

## 动作结果

| 结果 | 含义 |
| --- | --- |
| `PASS` | 动作实际执行，目标关联正确，并有 Provider 返回的可追溯成功 Evidence |
| `FAIL` | 动作实际执行并返回失败 Evidence |
| `BLOCKED` | 动作未开始，或开始后无法获得可信、完整、当前目标的结果 |
| `NOT_CONFIGURED` | `REQUIRED` 能力未配置，因此动作未调用；必须引用能力状态 Evidence |

能力状态与动作结果必须使用不同字段记录。`CONFIGURED` 不是 `PASS`，`NOT_CONFIGURED` 不是可跳过项；
动作成功也不自动使 Workflow 或 Environment Gate `PASS`。

## 适用性判定

每项候选外部能力或检查必须先记录：

- `REQUIRED`：本次范围需要该能力，随后必须完成 Provider preflight 和动作；
- `NOT_APPLICABLE`：本次范围不需要该能力，并记录可验证理由；不调用 Provider；
- 适用性未知：不允许默认成 `NOT_APPLICABLE`，依赖它的 Workflow 或 Gate 为 `BLOCKED`。

`NOT_APPLICABLE` 是适用性，不是 Provider 能力状态或动作成功结果。

Observability 不能作为一个模糊的整体跳过：Logs、Metrics、Tracing 必须分别判定适用性、做 preflight，
并记录精确目标、查询时间窗、查询或 Run ID 和 Evidence。任一 `REQUIRED` 子能力未配置时，其动作记为
`NOT_CONFIGURED`，依赖 Gate 为 `BLOCKED`；Production 技术指标与错误率必须来自真实 Metrics Evidence。

## 必需证据

每次能力 preflight 或外部动作至少记录：

- 适用性判定及其 Evidence；
- Provider、能力名称、精确动作目标，以及 endpoint/Host 标识或未配置事实；
- 当前身份或认证验证结果，不记录敏感凭据；
- 时间、请求或 Run ID、动作结果及 Evidence 位置；
- 失败或阻塞时的已改变目标、恢复条件和下一安全动作。

Build、Artifact 的 preflight 和动作记录 Release、默认分支 Commit 与动作目标；Artifact 动作成功产生
Digest 前明确记录 `NOT_AVAILABLE`，不得虚构摘要。Digest 产生后的环境 capability preflight 与动作
Evidence 才必须同时包含 Release、Commit、Artifact Digest 和目标环境。Logs、Metrics、Tracing 还要
记录精确查询目标、查询时间窗和 Query、Request 或 Run Evidence。

## Provider 专用适配器规则

只有在真实服务、endpoint、认证方式、平台命令和返回 Evidence 结构均已确认后，才可为该 Provider 创建
最小 Adapter。不能为未来 Provider 预建接口、脚本或配置；Provider 更换后必须重新 preflight。

金丝雀（Canary）、滚动（Rolling）、迁移、回滚和只读数据库检查只能使用面向精确目标且已确认的
平台原生命令与规则。Database Read-only 还必须验证精确 endpoint、database、schema、只读身份和有界
查询；拒绝写语句、可能产生事务副作用的语句或未脱敏结果。不能证明只读边界或适用性未知时为
`BLOCKED`。没有 Provider Evidence 时不选择策略、不拼装命令、不执行查询，也不模拟成功。

## GitHub Provider 基线

[GitHub Delivery](../skills/github-delivery/SKILL.md) 对 `github-cli` 做逐次 preflight。必须验证 `gh`
存在、当前 Host 认证有效、目标 Repository 可访问，以及 Remote、Head、Base 和 SHA 关联一致，才可将
对应能力标为 `CONFIGURED`；Draft PR、required CI 和 Review 动作仍分别产生动作 Evidence。

当前本地 preflight 未找到 `gh`，因此 `github-cli` 是 `NOT_CONFIGURED`。认证、Repository、PR、CI
与 Review 不能验证，依赖链保持 `BLOCKED`。一次性本地 bare Remote 只证明本地 `git push` 行为，
不能作为 GitHub Provider 成功 Evidence。

## Phase 6 环境 Provider 基线

当前未验证面向本 Workspace 精确服务与环境目标的 Artifact、Build、Deployment、Environment Testing、
Logs、Metrics、Tracing 或 Database Read-only Provider、endpoint、目标身份与平台动作 Evidence，能力
状态如下：

| 能力 | 当前状态 | Provider | Endpoint | 当前动作记录 |
| --- | --- | --- | --- | --- |
| Artifact | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Build | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Deployment | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Environment Testing | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Logs | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Metrics | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Tracing | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |
| Database Read-only | `NOT_CONFIGURED` | `null` | `null` | `NOT_CONFIGURED`（未调用） |

因此当前 Build、环境推进、环境测试、可观测查询和数据库只读查询均不得执行；Promotion 与 Release
保持 `BLOCKED`。解除阻塞需要提供真实配置并针对精确目标重新 preflight，不能复用本段说明作为动作
Evidence。
