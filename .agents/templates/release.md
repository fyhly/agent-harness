# 发布（Release）：<标题>

## 元数据

- Release ID：`<新日期型 Requirement 使用 REL-YYYYMMDD-slug；旧 Requirement 与其他四类使用 REL-至少三位序号>`
- 父工作项：`<相对链接>`
- 状态：`<BLOCKED|RELEASED|ROLLED_BACK|FAIL>`
- 负责人：`<负责人>`
- 目标日期：`<YYYY-MM-DD 或 UNKNOWN>`
- 包含的问题单：`<相对链接列表>`

元数据“状态”是 Release 唯一权威生命周期状态；下文只记录 Gate 与 Evidence，证据未完整前保持 `BLOCKED`。

## 范围

- 包含的变更：`<问题单或变更>`
- 明确排除项：`<排除的变更或 NONE>`
- 发布对象：`<服务、版本或其他精确对象>`

## Provider 能力 Preflight

每个能力按精确环境或动作目标重复一行，并分配可由后续动作引用的稳定 Evidence ID。

| 能力 Evidence ID | 能力 | 目标环境 / 动作 | 适用性 | 适用性 Evidence | Provider | Endpoint/Host | 能力状态 | 身份检查 | 时间 | Provider Evidence / 恢复条件 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<CAP-ARTIFACT>` | Artifact | Build Once | `REQUIRED` | `环境推进固定需要` | `<名称或 null>` | `<标识或 null>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED>` | `<结果>` | `<时间戳>` | `<引用>` |
| `<CAP-BUILD>` | Build | Build Once | `REQUIRED` | `Build Once 固定需要` | `<名称或 null>` | `<标识或 null>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED>` | `<结果>` | `<时间戳>` | `<引用>` |
| `<CAP-DEPLOY-ENV>` | Deployment | `<Daily\|Staging\|Production>` | `REQUIRED` | `环境推进固定需要` | `<名称或 null>` | `<标识或 null>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED>` | `<结果>` | `<时间戳>` | `<引用>` |
| `<CAP-TEST-ENV>` | Environment Testing | `<Daily\|Staging\|Production>` | `REQUIRED` | `Environment Gate 固定需要` | `<名称或 null>` | `<标识或 null>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED>` | `<结果>` | `<时间戳>` | `<引用>` |
| `<CAP-LOGS-ENV>` | Logs | `<Daily\|Staging\|Production>` | `<REQUIRED\|NOT_APPLICABLE>` | `<理由和引用>` | `<名称、null 或 —>` | `<标识、null 或 —>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED\|—>` | `<结果或 —>` | `<时间戳>` | `<引用>` |
| `<CAP-METRICS-NONPROD>` | Metrics | `<Daily\|Staging>` | `<REQUIRED\|NOT_APPLICABLE>` | `<理由和引用>` | `<名称、null 或 —>` | `<标识、null 或 —>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED\|—>` | `<结果或 —>` | `<时间戳>` | `<引用>` |
| `<CAP-METRICS-PROD>` | Metrics | Production | `REQUIRED` | `Production 验证固定需要` | `<名称或 null>` | `<标识或 null>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED>` | `<结果>` | `<时间戳>` | `<引用>` |
| `<CAP-TRACING-ENV>` | Tracing | `<Daily\|Staging\|Production>` | `<REQUIRED\|NOT_APPLICABLE>` | `<理由和引用>` | `<名称、null 或 —>` | `<标识、null 或 —>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED\|—>` | `<结果或 —>` | `<时间戳>` | `<引用>` |
| `<CAP-DB-ENV>` | Database Read-only | `<Daily\|Staging\|Production>` | `<REQUIRED\|NOT_APPLICABLE>` | `<理由和引用>` | `<名称、null 或 —>` | `<标识、null 或 —>` | `<CONFIGURED\|NOT_CONFIGURED\|BLOCKED\|—>` | `<结果或 —>` | `<时间戳>` | `<引用>` |

带 `ENV` 的行按每个实际环境分别复制。适用性未知时 Gate 为 `BLOCKED`；`—` 只可用于有 Evidence 的
`NOT_APPLICABLE`，且对应动作也用 `—` 表示未调用。Migration 另在下文记录适用性和动作。

## 人工 Merge 与一次构建制品

- Merge Evidence：`<人工 Merge 引用或 BLOCKED>`
- 默认分支：`<名称或 NOT_AVAILABLE>`
- 默认分支 Commit：`<完整提交标识或 NOT_AVAILABLE>`
- Build 能力 Evidence ID：`<CAP-BUILD>`
- Build Provider / Endpoint / Request 或 Run ID：`<Provider / endpoint / 标识或 NOT_CONFIGURED>`
- Build 动作结果 / 时间：`<PASS|FAIL|BLOCKED|NOT_CONFIGURED> / <时间戳>`
- Build Action Evidence：`<引用或 NOT_CONFIGURED>`
- Artifact 能力 Evidence ID：`<CAP-ARTIFACT>`
- Artifact Provider / Endpoint / Request 或 Run ID：`<Provider / endpoint / 标识或 NOT_CONFIGURED>`
- Artifact 动作结果 / 时间：`<PASS|FAIL|BLOCKED|NOT_CONFIGURED> / <时间戳>`
- Artifact Action Evidence：`<引用或 NOT_CONFIGURED>`
- Artifact ID：`<标识或 NOT_AVAILABLE>`
- Artifact Digest：`<不可变摘要或 NOT_AVAILABLE>`
- 不可变性 Evidence：`<引用或 NOT_CONFIGURED>`

同一 Digest 必须依次推进到 Daily、Staging 和 Production。任何重建都必须使用新的 Build Run、Digest
和推进记录。

## 外部动作与环境关卡

| 源 → 目标 | Artifact Digest | Deployment 动作 | Environment Testing 动作 | 可观测/DB 动作 | Gate 状态 | Gate Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Local → Daily | `<摘要>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<下表 Action Evidence ID>` | `<NOT_EVALUATED\|PASS\|FAIL\|BLOCKED>` | `<引用>` |
| Daily → Staging | `<同一摘要>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<下表 Action Evidence ID>` | `<NOT_EVALUATED\|PASS\|FAIL\|BLOCKED>` | `<引用>` |
| Staging → Production | `<同一摘要>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<能力 Evidence ID / 精确目标 / Request 或 Run ID / 时间 / 结果 / Action Evidence>` | `<下表 Action Evidence ID>` | `<NOT_EVALUATED\|PASS\|FAIL\|BLOCKED>` | `<引用>` |

## 可观测与数据库只读动作

| Action Evidence ID | 环境 | 子能力 / 检查 | 能力 Evidence ID | 适用性 | 精确目标 | 查询时间窗 | Query / Request / Run ID | 结果 | Action Evidence / N/A 理由 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<ACT-METRICS-TECHNICAL>` | Production | Metrics / Technical Metrics | `<CAP-METRICS-PROD>` | `REQUIRED` | `<服务/资源>` | `<起止时间>` | `<标识>` | `<PASS\|FAIL\|BLOCKED\|NOT_CONFIGURED>` | `<引用>` |
| `<ACT-METRICS-ERROR-RATE>` | Production | Metrics / Error Rate | `<CAP-METRICS-PROD>` | `REQUIRED` | `<服务/资源>` | `<起止时间>` | `<标识>` | `<PASS\|FAIL\|BLOCKED\|NOT_CONFIGURED>` | `<引用>` |
| `<ACT-ENV-CAPABILITY>` | `<Daily\|Staging\|Production>` | `<Logs\|Tracing\|Database Read-only\|非 Production Metrics>` | `<能力 Evidence ID>` | `<REQUIRED\|NOT_APPLICABLE>` | `<服务/资源；DB 还含 endpoint/database/schema>` | `<起止时间或 —>` | `<有界查询、标识或 —>` | `<PASS\|FAIL\|BLOCKED\|NOT_CONFIGURED\|—>` | `<引用或 N/A 理由>` |

带 `ENV` 的动作按实际环境与子能力分别复制。只有有 Evidence 的 `NOT_APPLICABLE` 可以使用 `—`，表示
Provider 未调用且没有动作成功结果。

- Database Read-only 身份：`<已验证只读身份或 NOT_CONFIGURED>`
- Database Read-only 安全核对：`<无写语句、无事务副作用、查询有界、结果已脱敏及 Evidence>`

## Rollout 方案

- 方案 ID / Revision / 内容 Digest / 稳定引用：`<标识 / 修订 / 摘要 / 引用或 BLOCKED>`
- 精确 Production 目标：`<服务、环境和部署对象>`
- Deployment 能力 Evidence ID / Provider / Endpoint：`<能力 Evidence ID / Provider / endpoint>`
- 策略：`<金丝雀（Canary）|滚动（Rolling）|真实平台策略|NOT_CONFIGURED>`
- Provider 规则 / 命令 Evidence：`<引用或 NOT_CONFIGURED>`
- 批次、比例与暂停 / 继续 / 停止条件：`<真实平台配置或 BLOCKED>`

## Migration 计划与动作

- 适用性 / Evidence：`<REQUIRED|NOT_APPLICABLE> / <理由和引用>`
- 方案 ID / Revision / 内容 Digest / 稳定引用：`<标识 / 修订 / 摘要 / 引用或 —>`
- 精确环境 / 目标：`<环境 / 数据或配置对象或 —>`
- 能力 Evidence ID：`<Provider 能力 Evidence ID 或 —>`
- Provider / Request 或 Run ID：`<Provider / 标识或 NOT_CONFIGURED / —>`
- 动作结果 / 时间：`<PASS|FAIL|BLOCKED|NOT_CONFIGURED|—> / <时间戳或 —>`
- Action Evidence / 恢复条件：`<引用或 N/A 理由>`
- 兼容性 / 回退 Evidence：`<引用、N/A 理由或 BLOCKED>`

## Rollback 方案

- 方案 ID / Revision / 内容 Digest / 稳定引用：`<标识 / 修订 / 摘要 / 引用或 BLOCKED>`
- 精确环境 / 发布对象：`<环境 / 服务或部署对象>`
- 目标 Artifact Digest：`<该环境上一已验证摘要或 UNKNOWN>`
- 触发条件：`<可观察条件>`
- Provider 能力 Evidence ID / Provider / Endpoint：`<能力 Evidence ID / Provider / endpoint 或 NOT_CONFIGURED>`
- 授权模式：`<PREAUTHORIZED_IN_PRODUCTION_APPROVAL|ASK_HUMAN_ON_TRIGGER>`
- 允许动作集合与停止 / 升级边界：`<真实平台动作和边界或 BLOCKED>`
- 恢复验证方案：`<Health、Smoke、指标、错误率、业务和观察窗引用>`

## Production 人工批准

- 决定：`<APPROVED|REJECTED|PENDING>`
- 批准人 / 决策 ID：`<人工批准人 / 标识或 PENDING>`
- 批准时间 / 执行窗口：`<时间戳 / 起止时间或 PENDING>`
- 绑定 Release ID：`<本 Release ID>`
- 绑定 Commit / Artifact Digest：`<完整提交标识 / 摘要>`
- 绑定环境 / 范围：`<Production / 精确发布对象>`
- 绑定 Rollout 方案 ID / Revision / 内容 Digest：`<标识 / 修订 / 摘要>`
- 绑定 Migration 方案 ID / Revision / 内容 Digest：`<标识 / 修订 / 摘要或 NOT_APPLICABLE>`
- 绑定 Rollback 方案 ID / Revision / 内容 Digest：`<标识 / 修订 / 摘要>`
- 绑定 Rollback 授权模式：`<PREAUTHORIZED_IN_PRODUCTION_APPROVAL|ASK_HUMAN_ON_TRIGGER>`
- 回滚授权边界：`<允许的动作、目标和停止边界>`
- Evidence：`<引用或 PENDING>`

任一绑定方案的 Revision 或内容 Digest 改变都会使本次批准失效，必须重新 `ASK_HUMAN`。

## Production 发布后验证

- Health：`<动作结果、Run ID、时间和 Evidence>`
- Smoke：`<动作结果、Run ID、时间和 Evidence>`
- Technical Metrics：`<ACT-METRICS-TECHNICAL 的 PASS Evidence、查询窗口和结果>`
- Error Rate：`<ACT-METRICS-ERROR-RATE 的 PASS Evidence、阈值、查询窗口和结果>`
- Business Result：`<动作结果、验证对象和 Evidence>`
- Stability Window：`<起止时间、结果和 Evidence 或 PENDING>`

## 失败与 Troubleshooting

- 停止位置：`<环境、阶段或 NONE>`
- 失败 Evidence：`<引用或 NONE>`
- Troubleshooting 记录：`<相对链接或 NONE>`
- 已改变目标：`<对象列表或 NONE>`

## 回滚与 Incident

- Rollback 方案 ID / Revision：`<已批准标识 / 修订>`
- 精确环境 / 发布对象：`<环境 / 服务或部署对象>`
- 触发条件：`<已批准回滚触发条件>`
- 触发判定 / Evidence：`<TRIGGERED|NOT_TRIGGERED> / <引用>`
- 目标 Artifact Digest：`<已批准的上一验证摘要或 UNKNOWN>`
- 上一版本验证 Evidence：`<引用或 UNKNOWN>`
- Provider / Endpoint / 能力 Evidence ID：`<Provider / endpoint / 能力 Evidence ID 或 NOT_CONFIGURED>`
- Request 或 Run ID / 时间：`<标识 / 时间戳、NOT_CONFIGURED 或 —>`
- 动作结果 / Action Evidence：`<PASS|FAIL|BLOCKED|NOT_CONFIGURED> / <引用>，或 — / —`
- 已改变目标：`<精确对象列表或 NONE>`
- 回滚授权核对：`<IN_SCOPE|ASK_HUMAN 及 Evidence>`
- 恢复验证：`<Health、Smoke、指标、错误率、业务和观察窗 Evidence，或 —>`
- Incident：`<独立 Incident Work Item 相对链接或 NONE>`

`NOT_TRIGGERED` 时不得调用 Rollback Provider：Request/Run、时间、动作结果、Action Evidence 和恢复验证
均填 `—`，已改变目标填 `NONE`；这不构成 Rollback `PASS`。`TRIGGERED` 时现有动作与恢复字段全部必填。

## 结果

- 最终 Gate 结论：`<PASS|FAIL|BLOCKED>`
- 对应权威状态 Evidence：`<支持元数据状态的引用列表>`
- 后续问题单：`<相对链接或 NONE>`

`ROLLED_BACK` 表示已验证恢复，不等于 `RELEASED`。
