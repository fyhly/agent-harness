# 交付安全（Delivery Safety）

## 目的

定义从本地开发到环境发布都不可绕过的安全底线。

## 仓库与隔离

- `repos/<service>/` 是独立 Git Repository 的基准视图，不直接进行 Work Item 开发；
- 外层 Workspace 不把 `repos/<service>/` 或 `worktrees/...` 登记为 Submodule、Gitlink 或普通文件；
- 开发隔离单位固定为 `Issue → Plan → Branch → Worktree → PR`；
- 实际开发仅位于 `worktrees/<work-item-id>/<issue-id>-<service>/`；
- 一个 Work Item、同一 Service 可以有多个独立 Issue 和 Worktree；
- 禁止直接修改默认分支，禁止 Force Push，禁止跨 Issue 混入无关修改。

## Worktree 安全

- 创建、检查和清理必须通过 [Issue Worktree Skill](../skills/issue-worktree/SKILL.md)，先解析
  Repository、规范路径、Branch 和现有登记关系，再执行副作用；
- 重复创建必须幂等，不得为同一 Issue 重复建立 Branch 或 Worktree；
- 解析后的目标必须仍位于 `repos/` 或 `worktrees/` 的预期边界；路径穿越、符号链接越界、
  Repository/Branch/Worktree 关联不一致时返回 `BLOCKED`；
- 安全清理默认拒绝有未提交变更（dirty）的 Worktree；禁止使用 `--force` 绕过，禁止删除 Branch，
  也不得清理未登记、不属于精确目标的目录；
- 清理前后的状态、HEAD 和登记关系必须形成证据；失败时保留工作区，不以手工删除目录替代。

## 变更安全

- 实现应限制在已批准范围；发现破坏性变更、公共 API 或事件重大改变、核心数据模型或
  服务边界改变时，按 [Human Decision](human-decision.md) 阻塞并询问；
- 测试必须随行为变更更新，不得删除、Skip、弱化断言、吞异常或增加不合理 Timeout 来制造绿灯；
- Bug 和 Incident 的永久修复必须有回归测试；
- 数据或配置变更必须有迁移、兼容和回滚方案；
- 失败时进入 [Troubleshooting Workflow](../workflows/troubleshooting.md)，一次只验证一个主要假设。

## Review 与交付

- `LOCAL_READY` 只依赖本地能力，要求 Worktree 关联、本地测试和开发者自审有真实证据；PR、CI 和
  独立 Reviewer 属于后续交付，不作为本地状态前置；
- Commit 必须限定已确认范围；Push 前后核对精确 Remote、Branch 和 SHA，禁止 Force Push、隐式
  Fork、覆盖历史或向默认分支直接 Push；
- PR 默认创建为 Draft，并关联精确 Issue、Head、Base 和 SHA；已有匹配 PR 时检查复用，不重复创建；
- required CI 必须来自当前 PR Head SHA 的真实 Provider 结果；失败进入 Troubleshooting 修复循环，
  pending、未知、空结果或旧 SHA 结果均不得当作 `PASS`；
- 实现者先自审，再由独立 Reviewer 审阅；`CHANGES_REQUESTED` 修复后必须重新测试、Commit、Push、
  CI 和 Re-review；旧 SHA 的批准立即失效；
- Review、测试或 CI 的阻塞性结果未解决前不得推进；只有本地 SHA = 远端 SHA = PR Head SHA、
  required CI `PASS`、独立 Review `APPROVED` 且无阻塞项时才可标记 `READY_TO_MERGE`；
- 外部 Provider 状态遵循 [Provider Status](provider-status.md)，未配置不得声称 Push、PR、CI、
  Deploy 或 Observability 已成功；
- `READY_TO_MERGE` 不代表 Merge 批准；Merge、自动合并、Production Approval 和其他明确的人类
  决策不得由 Agent 推断或执行。

## Artifact 与环境

- 合并后默认分支最终 Commit 只构建一次；
- Daily、Staging、Production 必须推进同一不可变 Artifact 摘要；
- 环境严格按 [Environment Gates](environment-gates.md) 逐级推进；
- 不存在 Emergency Release 快捷通道；Production 默认需要人工批准；
- 部署成功不等于 Release 完成，必须完成发布后验证和稳定观察窗。

## 违规结果

发现安全底线被违反时立即停止受影响动作，结果为 `BLOCKED`；已有失败证据时为 `FAIL`。记录位置、
原因、恢复条件和已采取的安全措施，不以“临时跳过”继续推进。
