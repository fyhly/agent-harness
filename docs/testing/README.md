# Testing

保存项目级测试策略和规范。共享执行顺序、三级测试范围、版本 Evidence 与结果语义见
[Testing Workflow](../../.agents/workflows/testing.md)。

环境推进的检查类型与证据门禁由
[Environment Gates](../../.agents/policies/environment-gates.md) 和
[Promotion Workflow](../../.agents/workflows/promotion.md) 定义。具体服务的测试命令、测试套件、数据、
阈值和环境策略只能在真实服务及 Environment Testing Provider 接入后创建，不根据协议占位或猜测。

Environment Testing Provider 与 Daily、Staging、Production 的可用性由每次任务按当前 preflight、
[Environment Gates](../../.agents/policies/environment-gates.md) 和当前 Evidence 验证；未执行、未知或空结果不得记录为 `PASS`。
