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

## Phase 2 行为

Phase 2 不接入真实 Provider。因此需要真实外部动作的 Workflow 必须：

1. 将该能力标为 `NOT_CONFIGURED`；
2. 不调用、不模拟、不伪造外部动作；
3. 将依赖该动作的 Workflow 或 Gate 标为 `BLOCKED`；
4. 明确未来由哪个能力和哪类证据解除阻塞。
