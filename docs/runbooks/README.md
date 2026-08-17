# Runbooks

这里保存两类有 Evidence 支撑的长期操作手册：

- 已接入 Service 的部署、验证和回滚步骤；
- 不绑定具体 Service 的公共排障与 Provider 操作方法。

公共手册索引：

- [MetaHub Sandbox 日志查询](metahub-log-query.md)：从 Aone Sandbox 定位单个实例并查询即时日志。
- [SLS 日志查询](sls-log-query.md)：使用 `aliyun` CLI 只读查询 SLS 日志的统一流程。

每个已接入 Service 的稳定部署方式写在：

```text
docs/runbooks/<service>-deployment.md
```

文件名由 `services.yaml` 的 Service ID 推导，不在其他配置中重复登记。Repository Onboarding 只根据项目内
真实文件、Provider 只读 Evidence 或用户明确确认生成 Runbook；无法确认完整部署方式时不猜测、不创建
占位文件，Onboarding 保持 `BLOCKED`。

## Deployment Runbook 固定结构

每个 Deployment Runbook 只包含以下五部分：

1. `## 项目与目标`：Service、Repository、部署 Provider 和稳定目标标识。
2. `## 环境与流水线`：适用环境及对应 Pipeline、Target、域名或 Endpoint；不适用项写明真实原因。
3. `## 部署步骤`：前置检查与参数化执行命令，不写历史任务 ID。
4. `## 部署后验证`：Health、Smoke、Version、Metrics、Error Rate 的真实检查与阈值。
5. `## 回滚与人工边界`：触发条件、上一稳定 Artifact 的确定方式、回滚动作、恢复验证及必须人工确认的边界。

Runbook 保存“如何操作”，不保存某次操作的状态。Commit、Artifact Digest、CR/Run ID、执行时间、本次批准、
验证结果和日志属于具体 Release；Token、密码、私钥和认证 Header 任何位置都不得保存。

域名按 Daily、Staging、Production 分环境记录。应用名必须来自项目文件、Provider Evidence 或用户确认；
先核对 Aone 环境映射，再查 Normandy `app-env`、`uni-connect`，并用 `domain`、VIP、证书记录补查。VIP 空
结果不能单独证明没有域名；适用来源均无记录时写 `NOT_CONFIGURED`，依赖域名的验证保持 `BLOCKED`，
不得猜测或写占位值。

Repository Onboarding 不执行 Runbook 中的命令，也不运行构建、测试或部署。真实环境动作仍必须遵守
[Promotion Workflow](../../.agents/workflows/promotion.md)、
[Release Workflow](../../.agents/workflows/release.md) 和人工决策边界。
