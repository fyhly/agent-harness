# Runbooks

保存部署、回滚、排障等操作手册。

通用发布顺序和安全边界由 [Promotion Workflow](../../.agents/workflows/promotion.md) 与
[Release Workflow](../../.agents/workflows/release.md) 定义。只有真实服务、部署平台、环境目标、
日志/指标/链路追踪的可观测范围、数据库只读目标和已验证操作具备后，才为具体 Provider 创建可执行
Runbook；不提供猜测的命令或占位步骤。

当前相关 Provider 均为 `NOT_CONFIGURED`，环境推进和回滚请求保持 `BLOCKED`，且不执行 Production。
