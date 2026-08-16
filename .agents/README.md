# .agents

保存 Agent 的正式研发协议：

- `workflows/`：何时按什么流程推进；
- `policies/`：必须遵守的规则与 Gate；
- `roles/`：各职责的输入、输出和交接边界；
- `templates/`：研发产物的标准结构；
- `skills/`：具体能力必须遵守的 Skill Contract。

执行任务时先选择 Workflow，再应用对应 Policy、Role 和 Template；只有已配置且产生可验证证据的 Skill 才能返回成功。

当前实现 Phase 6：在人工 Merge 与已验证默认分支 Commit 之后，由
[Promotion](workflows/promotion.md)、[Release](workflows/release.md) 和
[Environment Gates](policies/environment-gates.md) 定义 Build Once、逐级环境 Gate、Production 人工批准、
发布后验证与回滚协议。

当前 `github-cli` 仍为 `NOT_CONFIGURED`，Phase 5 外部交付 Gate 保持 `BLOCKED`。仓库也没有真实服务、
应用/流水线/环境端点、Artifact Digest、日志/指标/链路追踪的可观测范围或数据库只读目标；Artifact、
Build、Deployment、Environment Testing、Observability 与 Database Read-only Provider 均为
`NOT_CONFIGURED`，Daily、Staging、Production Gate 均为 `BLOCKED`。本地协议就绪不表示真实发布成功，
当前不执行 Production 或伪造 `PASS`。
