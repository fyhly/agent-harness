# .agents

保存 Agent 的正式研发协议：

- `workflows/`：何时按什么流程推进；
- `policies/`：必须遵守的规则与 Gate；
- `roles/`：各职责的输入、输出和交接边界；
- `templates/`：研发产物的标准结构；
- `skills/`：具体能力必须遵守的 Skill Contract。

执行任务时先选择 Workflow，再应用对应 Policy、Role 和 Template；只有已配置且产生可验证证据的 Skill 才能返回成功。

在人工 Merge 与已验证默认分支 Commit 之后，由
[Promotion](workflows/promotion.md)、[Release](workflows/release.md) 和
[Environment Gates](policies/environment-gates.md) 定义 Build Once、逐级环境 Gate、Production 人工批准、
发布后验证与回滚协议。

Provider、Endpoint、Environment 与可观测能力的状态由每次任务的动态 preflight 和当前 Evidence 确定；
执行外部动作前请读取 [Provider Status](policies/provider-status.md) 与
[Environment Gates](policies/environment-gates.md)，并遵循具体 Skill 的输入、输出和安全契约。协议就绪不等于
真实发布成功，未知或未验证结果不得视为成功。
