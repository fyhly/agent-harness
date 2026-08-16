# 领域文件规则

本目录只保存已确认业务领域的事实文件。当前没有领域文件；本 `README.md` 仅定义规则，不代表一个领域。

## 创建条件

仅当证据能确认领域身份和边界时，才创建 `domains/<domain-id>.md`。`domain-id` 使用稳定的小写 kebab-case；不得根据服务名、Repository 名或目录结构猜测领域。

## 单域文件格式

每个领域独占一个 Markdown 文件，并按以下顺序包含：

1. `# <已确认领域名称>`
2. `## 身份（Identity）`：`id` 和已确认名称。
3. `## 边界（Boundary）`：范围内、范围外事实；未知内容写 `UNKNOWN`。
4. `## 职责（Responsibilities）`：有证据的领域职责。
5. `## 服务引用（Service References）`：仅列 `services.yaml` 中存在的服务 ID。
6. `## 证据（Evidence）`：列出 `id`、`source_type`、`reference`、`locator`、`claim`，易变化来源另列 `observed_at`。

正文事实使用 `[evidence:<id>]` 引用本文件“证据（Evidence）”中的条目。证据规则与 [`../README.md`](../README.md) 一致。

## 一致性规则

- 文件名中的 `domain-id`、“身份（Identity）”的 `id` 和 `services[].domain_refs` 必须一致。
- “服务引用（Service References）”与 `services.yaml` 对该文件的 `domain_refs` 必须双向一致。
- 没有证据的职责、服务归属或边界不写入文件；无法确认时使用 `UNKNOWN`，不创建占位领域。
- 领域拆分、合并、重命名或边界冲突属于服务边界决策，必须先 `ASK_HUMAN`。
