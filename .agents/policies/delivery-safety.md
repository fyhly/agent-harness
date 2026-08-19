# 交付安全（Delivery Safety）

## 目的

定义从本地开发到环境发布都不可绕过的安全底线。

## 仓库与隔离

- `repos/<service>/` 是独立 Git Repository 的基准视图，不直接进行 Work Item 开发；
- 外层 Workspace 不把 `repos/<service>/` 或 `worktrees/...` 登记为 Submodule、Gitlink 或普通文件；
- 开发隔离链固定为 `Work Item → Issue → Plan → Branch → Worktree → PR`；每个 Issue 必须有唯一同名 Plan、
  独立 Branch、精确 Worktree 和对应 PR/MR 交付记录；
- 新建 Branch 一律使用 `feature/<issue-topic>`；`issue-topic` 直接取自 Issue ID 的小写 kebab-case 语义后缀，
  不包含 Work Item ID、Issue 序号或 Service ID；历史 Branch 前缀不作为新建样板；
- `target_type: service` 的 Issue 绑定 `services.yaml` 中已确认的 Service，实际开发仅位于
  `worktrees/<work-item-id>/<issue-id>-<service>/`；
- `target_type: workspace` 的 Issue 面向外层 Agent Harness，不绑定 Service；隔离单位是从已验证 `master`
  基线创建的 Issue Branch，不创建 Service Worktree，也不在 `repos/<service>/` 中实施；
- 一个 Work Item、同一 Service 可以有多个独立 Issue 和 Worktree；
- 禁止直接修改默认分支，禁止 Force Push，禁止跨 Issue 混入无关修改。

## Worktree 安全

- `target_type: service` 的创建、检查和清理必须通过 [Issue Worktree Skill](../skills/issue-worktree/SKILL.md)，
  先解析 Repository、规范路径、Branch 和现有登记关系，再执行副作用；
- `target_type: workspace` 不调用该 Skill 的 Service 输入契约；按 Issue/Plan 从已验证 `master` 基线使用普通
  Git Worktree/Branch 隔离，仍须在副作用前核对目标路径、Branch、HEAD、登记关系和 clean 状态；
- 重复创建必须幂等，不得为同一 Issue 重复建立 Branch 或 Worktree；
- `target_type: service` 的解析目标必须仍位于 `repos/` 或 `worktrees/` 的预期边界；`target_type: workspace`
  只接受 Issue/Plan 明确批准的 Workspace Worktree 路径；两类目标都必须拒绝路径穿越、符号链接越界和
  Repository/Branch/Worktree 关联不一致，并返回 `BLOCKED`；
- 安全清理默认拒绝有未提交变更（dirty）的 Worktree；禁止使用 `--force` 绕过，禁止删除 Branch，
  也不得清理未登记、不属于精确目标的目录；
- 清理前后的状态、HEAD 和登记关系必须形成证据；失败时保留工作区，不以手工删除目录替代。
- 仅在对应 PR/MR 已由人工 Merge，且已用平台状态与目标分支的当前 Evidence 确认合并完成后，才可清理其精确
  Worktree；Service 目标使用 Skill 的安全清理，Workspace 目标使用普通 `git worktree remove`；两者都只清理
  已确认 clean、已登记的目标，不使用 `--force`，不删除 Branch。

## 变更安全

- 实现应限制在已批准范围；发现破坏性变更、公共 API 或事件重大改变、核心数据模型或
  服务边界改变时，按 [Human Decision](human-decision.md) 阻塞并询问；
- 测试必须随行为变更更新，不得删除、Skip、弱化断言、吞异常或增加不合理 Timeout 来制造绿灯；
- Bug 和 Incident 的永久修复必须有回归测试；
- 数据或配置变更必须有迁移、兼容和回滚方案；
- 必须保护任务外的既有修改、未跟踪文件和工具产物；不得擅自删除、覆盖、提交或为其新增忽略规则；暂存和
  提交只能使用当前 Issue 的精确允许路径；
- 失败时进入 [Troubleshooting Workflow](../workflows/troubleshooting.md)，一次只验证一个主要假设。

## Review 与交付

- 动作路由必须按目标与当前 Provider 契约选择：Worktree 使用适用的 Issue Worktree 能力，Commit/Push 使用
  [Git Delivery](../skills/git-delivery/SKILL.md)，PR/CI/Review 使用目标 Repository 对应的交付 Provider；
  不把通用交付链固定到 GitHub 或其他特定 Provider。
- `LOCAL_READY` 只依赖本地能力，要求 Worktree 关联、本地测试和开发者自审有真实证据；PR、CI 和
  独立 Reviewer 属于后续交付，不作为本地状态前置；
- 提交前必须显式执行 `git fetch <remote>`，再将 `<remote>/master` 合并到当前 Branch；Fetch、Merge 或冲突
  处理失败时立即停止，不得在未同步的基线上提交；解决冲突后必须重新执行本 Issue 的验证，再进入精确 Commit；
- Commit 必须限定已确认范围；Push 前后核对精确 Remote、Branch 和 SHA，禁止 Force Push、隐式
  Fork、覆盖历史或向默认分支直接 Push；
- Fetch 与 Push 必须显式指定远端，不依赖默认 `origin`；动作前核对唯一实际 Push URL 的 Host 与目标 Repository，
  动作后用 `ls-remote` 核对显式远端同名 Branch 的 SHA 等于本地 HEAD，并记录 Host、Branch、SHA 和结果；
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

## 结构边界

- Workspace 顶层禁止新建 `contracts/`、`scripts/`、`config/`、`releases/`、`system/`、`adr/`；
- `.agents/` 下禁止新建 `contracts/`；
- `work/` 下的 Issue、Plan 和 Release 必须归属于具体父 Work Item，不创建全局 `issues/`、`plans/` 或
  `releases/` 集合；发现越界结构时停止并返回 `FAIL` 或 `BLOCKED`，不得用忽略规则掩盖。

## Artifact 与环境

- 合并后默认分支最终 Commit 只构建一次；
- Daily、Staging、Production 必须推进同一不可变 Artifact 摘要；
- 环境严格按 [Environment Gates](environment-gates.md) 逐级推进；
- 不存在 Emergency Release 快捷通道；Production 默认需要人工批准；
- 部署成功不等于 Release 完成，必须完成发布后验证和稳定观察窗。

## 违规结果

发现安全底线被违反时立即停止受影响动作，结果为 `BLOCKED`；已有失败证据时为 `FAIL`。记录位置、
原因、恢复条件和已采取的安全措施，不以“临时跳过”继续推进。
