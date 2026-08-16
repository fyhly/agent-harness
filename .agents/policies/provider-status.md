# 外部能力状态（Provider Status）

## 目的

统一描述 Git、CI、Artifact、Deployment、Observability、Database 等外部能力的真实状态，防止把
缺失配置或未执行动作报告为成功。

## 能力状态

| 状态 | 含义 | 对 Workflow 的影响 |
| --- | --- | --- |
| `CONFIGURED` | 已确认端点、身份和所需能力可用 | 允许尝试动作，不代表动作成功 |
| `NOT_CONFIGURED` | 未提供或未验证必要配置 | 不执行动作；依赖它的 Workflow 为 `BLOCKED` |
| `BLOCKED` | 已知存在权限、凭据、网络、配额或 Provider 故障 | 不继续依赖动作；记录证据和恢复条件 |

不得仅凭配置文件存在、命令可用或过去成功就标记 `CONFIGURED`；必须确认当前动作所需能力。

## 动作结果

- `PASS`：动作实际执行并有 Provider 返回的可追溯成功证据。
- `FAIL`：动作实际执行并返回失败证据。
- `BLOCKED`：动作未能开始或无法获得可信结果。

能力状态与动作结果必须分开记录。`CONFIGURED` 不是 `PASS`，`NOT_CONFIGURED` 不是
可跳过项，未知也不是成功。

## 必需证据

每次外部动作至少记录：

- Provider 和能力名称；
- 目标对象与环境；
- 时间、请求或运行标识；
- 结果及证据位置；
- 失败或阻塞时的恢复条件。

敏感凭据不得写入模板、日志或项目文档。

## Phase 5 GitHub Provider 基线

Phase 5 使用 [GitHub Delivery](../skills/github-delivery/SKILL.md) 对 `github-cli` 做逐次预检。必须先
验证 `gh` 存在、当前 Host 认证有效、目标 Repository 可访问，以及 Remote、Head、Base 和 SHA
关联一致，才可将该能力标为 `CONFIGURED`；随后每个 Draft PR、required CI 和 Review 动作仍须分别
产生 `PASS` Evidence。

当前本地预检未找到 `gh` 可执行文件，因此 `github-cli` 是 `NOT_CONFIGURED`。认证、Repository
访问、PR、CI 与 Review 不能验证，依赖链保持 `BLOCKED`。Phase 4 的一次性本地 bare Remote 只证明
本地 `git push` 行为，不是 GitHub，也不能作为 GitHub Provider、PR、CI 或 Review 成功证据。

解除阻塞需要安装 `gh`、完成当前 Host 认证，并对精确目标重新执行完整 preflight；不得复用本段状态
描述作为未来动作 Evidence。
