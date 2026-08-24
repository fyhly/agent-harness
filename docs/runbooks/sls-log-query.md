# SLS 日志查询

本文定义使用 `aliyun` CLI 只读查询阿里云日志服务 SLS 的公共流程，适用于原始日志检索、关键字或
Trace ID 定位，以及 SQL 聚合分析。本文不创建或修改 Project、LogStore、索引及其他云资源。

`master` 不保存业务目标。Project、LogStore、Region 和环境标签必须来自业务分支中的 Service Runbook、
当前 Provider Evidence 或用户明确确认；无法验证时停止查询，不猜测目标。

## 1. 前置检查

SLS 命令由插件 `aliyun-cli-sls` 提供，产品名是 `sls`：

```bash
aliyun version
aliyun configure list
aliyun sls --help
```

`aliyun log ...` 在当前 CLI 中不是有效产品，写成 `log` 会直接报 `'log' is not a valid product`。
CLI 会静默忽略未知参数，因此拼错的参数名不会报错，只会被丢弃；参数名必须来自 `aliyun sls <命令> --help`。
以上于 2026-08-17 用 `aliyun` `3.4.11` 只读验证。

不得读取、打印或写入 AccessKey ID、AccessKey Secret、STS Token。若当前身份未配置或失效，应由用户通过
组织批准的方式完成认证；查询任务本身不要求用户在对话中提供密钥。

填入已经验证的目标，不把真实值提交到公共文档：

```bash
SLS_REGION="<verified-region>"
SLS_PROJECT="<verified-project>"
SLS_LOGSTORE="<verified-logstore>"
```

`aliyun sls list-project --region "${SLS_REGION}"` 可以列出当前身份可见的 Project，但 `ListProject`
通过不代表 Project 内可读；Project、LogStore 仍必须由 Service Runbook、Provider Evidence 或用户确认。

## 2. 查询前检查索引

每次查询必须先读取索引：

```bash
aliyun sls get-index \
  --region "${SLS_REGION}" \
  --project "${SLS_PROJECT}" \
  --logstore "${SLS_LOGSTORE}"
```

检查结果中的全文索引 `line`、字段索引 `keys`，以及计划用于 SQL 的字段是否启用了 `doc_value`：

- 没有索引时停止，不发送日志查询。
- 原始日志优先使用索引检索；全文索引可使用 `*`，只有字段索引时使用已存在的字段表达式。
- SQL 仅用于聚合、排序或字段投影；相关字段必须支持 SQL 分析。
- 字段名、类型和大小写以本次 `get-index` 结果为准。

## 3. 查询最近时间窗口

SLS 使用 Unix 秒，`from` 包含起点，`to` 不包含终点。下面以最近一分钟为例：

```bash
SLS_TO="$(date +%s)"
SLS_FROM="$((SLS_TO - 60))"
SLS_INDEX_QUERY="<query-derived-from-current-index>"
```

执行原始日志查询。必须使用 `get-logs-v2`，不要使用已废弃的 `get-logs`：

```bash
aliyun sls get-logs-v2 \
  --region "${SLS_REGION}" \
  --project "${SLS_PROJECT}" \
  --logstore "${SLS_LOGSTORE}" \
  --from "${SLS_FROM}" \
  --to "${SLS_TO}" \
  --query "${SLS_INDEX_QUERY}" \
  --line 100 \
  --offset 0 \
  --reverse true
```

常见查询按当前索引改写：

- 全文索引原始日志：`SLS_INDEX_QUERY='*'`。
- 字段索引原始日志：`SLS_INDEX_QUERY='<indexed-field>:*'`。
- 关键字或 Trace ID：只在已索引字段上增加条件，并按需要扩大时间窗口。
- SQL 分析：使用 `'<index-search> | SELECT ...'`，并确认分析字段启用了 `doc_value`。

环境标签只能从实际日志中观察后使用。例如发现精确字段
`__tag__:__user_defined_id__` 后，才可以把对应环境值加入检索条件；不得从环境名称推断标签字段或值。

## 4. 完整性与分页

检查返回值中的 `meta.progress`：

- `Complete`：当前查询已完成。
- 非 `Complete`：使用完全相同的参数重试，直到完成或达到任务允许的等待边界。

单页最多读取 100 条。需要继续时保持时间窗口、查询表达式和排序不变，仅依次增加 `offset`：

```text
offset = 0, 100, 200, ...
```

报告结果时同时记录查询时间窗口、Project、LogStore、查询表达式、排序方向、返回条数和
`meta.progress`。不得把完整日志正文或可能含秘密的字段写入长期文档。

## 5. 故障定位

按以下顺序检查，不要通过切换账号绕过错误：

1. 时间范围是否覆盖事件，Unix 秒和时区换算是否正确。
2. `get-index` 返回的字段、类型、大小写及 SQL `doc_value` 是否匹配查询。
3. 查询语法是否属于索引检索或 SQL，是否错误混用了字段。
4. `meta.progress` 是否完成，分页是否遗漏。
5. Project、LogStore、Region、网络和当前身份权限是否正确。

`ListProject` 成功而 Project 内接口返回 401 是常见组合：当前身份可能只有账号级列表权限。此时报告缺失的
精确 action 与 resource（例如 `log:ListLogStores`、`log:GetIndex`、`log:GetLogStoreLogs`），由用户按组织
流程申请，不改用其他账号重试。

遇到 `Unauthorized` 或其他权限错误时立即停止，报告缺失权限和精确目标；不得要求在对话或文档中粘贴
AK/SK，也不得自行切换账号。
