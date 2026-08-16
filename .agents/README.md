# .agents

保存 Agent 的正式研发协议：

- `workflows/`：何时按什么流程推进；
- `policies/`：必须遵守的规则与 Gate；
- `roles/`：各职责的输入、输出和交接边界；
- `templates/`：研发产物的标准结构；
- `skills/`：具体能力必须遵守的 Skill Contract。

执行任务时先选择 Workflow，再应用对应 Policy、Role 和 Template；只有已配置且产生可验证证据的 Skill 才能返回成功。

当前实现 Phase 5：Issue Worktree、本地开发、Commit 和非 Force Push 已接线；GitHub PR、CI 与 Review
必须通过真实 Provider 验证。当前 `github-cli` 为 `NOT_CONFIGURED`，对应交付链保持 `BLOCKED`。
Artifact、环境推进、部署、Observability 和 Production Provider 属于 Phase 6，当前不执行。
