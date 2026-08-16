# 环境门禁（Environment Gates）

## 目的

定义固定环境链路 `Local → Daily → Staging → Production` 的准入与验收条件。不得跳级，也不得用
后续环境的结果倒推前序 Gate 通过。

## 通用证据规则

- 每项证据包含执行对象、时间、结果和可追溯位置；
- 外部检查先按 [Provider 状态](provider-status.md) 判定能力状态；
- 每次只推进到一个目标环境，失败或阻塞后停止后续推进；
- Production Approval 不能由历史批准、默认设置或 Agent 推断代替。

## Local 推进条件

必须验证适用的本地构建、代码检查、单元测试、服务集成测试和本地场景，并完成开发者自审。
Issue 满足 [Definition of Done](definition-of-done.md) 的本地实现完成条件后产生 `LOCAL_READY`；
此 Gate 不要求 Merge 后 Artifact、PR、CI 或独立 Review。

## Daily 至 Production 的 Artifact 规则

- Artifact 必须来自合并后默认分支的确定 Commit，并遵循一次构建；
- Daily、Staging、Production 使用同一 Artifact 摘要，任何重建都产生新的推进链路；
- 缺少 Commit、Artifact 摘要或构建证据时，Daily 及后续 Gate 保持 `BLOCKED`。

## Daily 推进条件

入口要求 Local Gate 与 [交付实现完成条件](definition-of-done.md) 通过，并验证：

- 目标服务使用预期 Artifact 摘要完成部署；
- 健康检查；
- 契约测试；
- 跨服务集成测试；
- Requirement 场景或对应 Work Item 场景。

## Staging 推进条件

入口要求 Daily Gate 通过且 Artifact 摘要未变，并验证：

- 冒烟测试、E2E 和回归测试；
- 兼容性；
- 适用的迁移；
- 回滚可执行性及结果。

## Production 准入条件

入口要求 Staging Gate 通过、Artifact 摘要未变、回滚与发布后验证计划可执行，并按照
[Human Decision](human-decision.md) 获得本次 Production 人工批准。

## Production 验证条件

部署动作成功后仍必须验证：

1. 健康检查和冒烟测试；
2. 技术指标和错误率；
3. 业务验证；
4. 稳定观察窗；
5. 未触发回滚条件。

只有全部通过才可把 Production Gate 标为 `PASS`。

## Gate 状态

- `NOT_EVALUATED`：尚未执行，不代表通过。
- `PASS`：全部必需检查有成功证据。
- `FAIL`：至少一项检查失败；停止推进并进入 Troubleshooting 或回滚。
- `BLOCKED`：缺少上游 Gate、人工批准、Artifact、证据或能力。
- `NOT_CONFIGURED`：所需 Provider 未配置；Provider 返回此状态，当前 Gate 为 `BLOCKED`。

当前 Phase 5 保留本环境 Gate 协议，但不配置 Artifact、Deployment、环境 Testing 或 Observability
Provider，也不执行环境推进；这些能力由 Phase 6 接入。未配置时 Provider 返回 `NOT_CONFIGURED`，
Gate 保持 `BLOCKED`。
