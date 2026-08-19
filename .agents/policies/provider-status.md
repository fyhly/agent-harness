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

## Repository 来源与逐次 preflight

涉及 Service 的外部动作先从 `docs/system/services.yaml` 读取该 Service 的实际 Repository 来源，再按本次精确
Repository、Remote、Branch/Head/Base/SHA、Provider、endpoint/Host 和身份执行 preflight。`target_type: workspace`
不伪造 Service 或 Provider 来源。GitHub 不是默认 Provider；Provider 选择必须由实际 Repository 来源和本次
preflight Evidence 决定。

来源、能力、endpoint/Host 或身份无法验证时，按 `NOT_CONFIGURED` 或 `BLOCKED` 记录并停止依赖该能力的动作；
不能把一次动作结果或旧 Evidence 写成后续动作的能力状态。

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
