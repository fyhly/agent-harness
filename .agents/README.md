# .agents

保存 Agent 的正式研发协议：

- `workflows/`：何时按什么流程推进；
- `policies/`：必须遵守的规则与 Gate；
- `roles/`：各职责的输入、输出和交接边界；
- `templates/`：研发产物的标准结构；
- `skills/`：具体能力必须遵守的 Skill Contract。

执行任务时先选择 Workflow，再应用对应 Policy、Role 和 Template；只有已配置且产生可验证证据的 Skill 才能返回成功。

当前 Phase 2 只定义协议，不接入真实 Repo、Worktree、CI/CD、部署或其他外部 Provider。
