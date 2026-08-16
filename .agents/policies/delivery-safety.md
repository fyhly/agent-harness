# 交付安全（Delivery Safety）

## 目的

定义从本地开发到环境发布都不可绕过的安全底线。

## 仓库与隔离

- `repos/<service>/` 是独立 Git Repository 的基准视图，不直接进行 Work Item 开发；
- 开发隔离单位固定为 `Issue → Plan → Branch → Worktree → PR`；
- 实际开发仅位于 `worktrees/<work-item-id>/<issue-id>-<service>/`；
- 一个 Work Item、同一 Service 可以有多个独立 Issue 和 Worktree；
- 禁止直接修改默认分支，禁止 Force Push，禁止跨 Issue 混入无关修改。

## 变更安全

- 实现应限制在已批准范围；发现破坏性变更、公共 API 或事件重大改变、核心数据模型或
  服务边界改变时，按 [Human Decision](human-decision.md) 阻塞并询问；
- 测试必须随行为变更更新，不得删除、Skip、弱化断言、吞异常或增加不合理 Timeout 来制造绿灯；
- Bug 和 Incident 的永久修复必须有回归测试；
- 数据或配置变更必须有迁移、兼容和回滚方案；
- 失败时进入 [Troubleshooting Workflow](../workflows/troubleshooting.md)，一次只验证一个主要假设。

## Review 与交付

- 实现者先自审，再由独立 Reviewer 审阅；
- Review、测试或 CI 的阻塞性结果未解决前不得推进；
- 外部 Provider 状态遵循 [Provider Status](provider-status.md)，未配置不得声称 Push、PR、CI、
  Deploy 或 Observability 已成功；
- Merge、Production Approval 和其他明确的人类决策不得由 Agent 推断完成。

## Artifact 与环境

- 合并后默认分支最终 Commit 只构建一次；
- Daily、Staging、Production 必须推进同一不可变 Artifact 摘要；
- 环境严格按 [Environment Gates](environment-gates.md) 逐级推进；
- 不存在 Emergency Release 快捷通道；Production 默认需要人工批准；
- 部署成功不等于 Release 完成，必须完成发布后验证和稳定观察窗。

## 违规结果

发现安全底线被违反时立即停止受影响动作，结果为 `BLOCKED`；已有失败证据时为 `FAIL`。记录位置、
原因、恢复条件和已采取的安全措施，不以“临时跳过”继续推进。
