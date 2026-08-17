# MetaHub Sandbox 日志查询

本文定义从 Aone Sandbox 进入 MetaHub，查询单个 Sandbox 实例日志的公共流程。它适合确认实例启动、
初始化和运行时输出；不创建、修改、登录或停止 Sandbox，也不替代 SLS 的历史检索与聚合分析。

`master` 不保存业务租户或 Sandbox ID。租户、实例和环境必须来自业务分支中的 Runbook、当前 Provider
Evidence 或用户明确确认；无法唯一确定目标时停止，不点击相似实例。

## 1. 确认查询目标

打开已经验证的租户页面：

```text
https://sandbox.aone.alibaba-inc.com/tenant/<verified-tenant>/sandbox
```

可以按 Sandbox ID、状态、Region 或 Metadata 搜索。打开日志前检查同一行中的：

1. 完整 Sandbox ID 与用户指定目标一致。
2. Metadata 与预期 Agent、管理方或模板一致。
3. 状态、Region、镜像及创建时间符合本次排查范围。
4. 实例尚未超过预计到期时间。

不要只根据列表顺序、截断 ID 或相似 Metadata 选择实例。

## 2. 进入 MetaHub

在精确实例行的“操作”列点击“日志”。Sandbox 平台会读取该实例的日志目标并打开 MetaHub 日志页；
应优先使用这个入口，不手工拼接 MetaHub URL。

MetaHub URL 会携带 Sandbox ID 等内部目标标识。不要把完整 URL、身份凭证或日志正文写入公共文档、提交
记录或群聊。进入日志页复核以下页面状态：

- 左侧显示“任务详情”。
- 主区域处于“日志”页签。
- 顶部存在“搜索日志”输入框。

以上任一项缺失时，不把当前页面视为已进入目标实例的 MetaHub 日志。

## 3. 搜索与记录 Evidence

在“搜索日志”中输入已知关键字、异常类型、Trace ID 或请求标识，定位当前页面已经加载的日志。搜索范围
和匹配行为以当前页面反馈为准；MetaHub 页面内搜索不能证明指定时间窗口的日志已经完整返回。

排查时按最小范围逐步增加条件：

1. 先确认页面有该 Sandbox 的原始输出。
2. 再搜索一个精确 Trace ID 或异常类型。
3. 没有命中时清除条件，核对实例和日志时间后重试。
4. 需要跨实例、精确时间窗口、分页或聚合时改用 [SLS 日志查询](sls-log-query.md)。

任务 Evidence 至少记录租户、Sandbox ID、Region、实例状态、观察时间、搜索条件及命中结论。长期文档中
只保留可复用步骤；日志正文、当前实例 ID 和一次性查询结果留在受控的任务记录中，并按需要脱敏。

## 4. 与 SLS 的选择边界

| 场景 | 首选入口 |
| --- | --- |
| 单个 Sandbox 的启动、初始化或即时运行输出 | MetaHub |
| 已知 Sandbox ID，需要快速搜索当前页面日志 | MetaHub |
| 需要明确 `from` / `to` 时间窗口和完整性状态 | SLS |
| 跨实例检索、分页、字段索引或 SQL 聚合 | SLS |

MetaHub 查询复用 Aone 登录态，不需要用户配置或粘贴 AK/SK。只有直接查询 SLS 时，才按 SLS Runbook
检查现有 `aliyun` CLI 身份和索引。

## 5. 空白或无命中的处理

按以下顺序检查：

1. 回到 Sandbox 列表，重新核对租户、完整 ID、Metadata、Region 和状态。
2. 检查实例是否已停止、失败或过期，并记录实际状态。
3. 清除“搜索日志”条件，确认是否存在任何原始输出。
4. 从正确实例行重新点击“日志”，避免复用旧实例的 MetaHub URL。
5. 仍为空时记录观察时间和页面状态；需要历史或结构化证据时转到 SLS 查询。

认证或权限错误应停止查询并报告精确租户与实例目标。不得要求用户在对话中提供 Cookie、Token、AK/SK，
也不得切换账号绕过权限。
