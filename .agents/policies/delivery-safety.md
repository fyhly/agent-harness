# 交付安全（Delivery Safety）

## 目的

定义从本地开发到环境发布都不可绕过的安全底线。

## 仓库与隔离

- `repos/<service>/` 是独立 Git Repository 的基准视图，不直接进行 Work Item 开发；
- 外层 Workspace 不把 `repos/<service>/` 或 `worktrees/...` 登记为 Submodule、Gitlink 或普通文件；
- 开发隔离单位固定为 `Issue → Plan → Branch → Worktree → PR`；
- 实际开发仅位于 `worktrees/<work-item-id>/<issue-id>-<target>/`；Target 必须明确为外层 `workspace` 或一个
  Service，名为 `workspace` 的 Service 使用 `service-workspace` 路径后缀消歧；
- 一个 Work Item、同一 Target 可以有多个独立 Issue 和 Worktree；Workspace protocol 目标复用同一 Skill，
  不允许原生 Git Bootstrap 例外；
- 目标 Base 为 `master` 时，Git Delivery 必须以 integrated frozen-tree master path guard 作为唯一执行 owner：
  exact staged Tree 只允许 `work/README.md` 和五类目录 README；业务分支允许跟踪 Work Item 实例；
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
- 必须保护任务外的既有修改、未跟踪文件和工具产物；不得擅自删除、覆盖、提交或为其新增忽略规则；暂存和
  提交只能使用当前 Issue 的精确允许路径；
- 注释最低要求：公共契约使用语言/框架标准文档注释；复杂或反直觉规则说明“为什么”；TODO/FIXME 关联
  Issue 或明确清理条件；行为变化同步更新相关注释；禁止无价值复述、注释掉的废弃代码和秘密；
- 失败时进入 [Troubleshooting Workflow](../workflows/troubleshooting.md)，一次只验证一个主要假设。

## Review 与交付

- `LOCAL_READY` 只依赖 Worktree 关联、本地验证和开发者自审的真实证据；PR、CI、Independent Review 与
  Formal Testing 都不是该本地状态的前置；
- 提交前必须显式 Fetch 目标 Remote，再把该 Remote 的最新 `master` 以普通 Merge 合入当前 Branch；同步或
  冲突处理失败时停止，解决冲突后重新执行当前 Issue 的完整验证；
- 顺序固定为：本地验证与 Self Review → 限定范围的本地 Commit SHA → 针对该 SHA 的 Independent Review
  → 非 Force Push → Draft PR/MR → 当前 SHA 的 required CI → Formal Testing；
- 只读 `inspect` 可在 Review 前执行 Remote preflight 且不得写本地配置或 Remote；当前 SHA Review `APPROVED`
  后由 Coordinator 通过 Git Delivery 把 canonical Git blob 以 CAS 绑定到 derived Git common-dir direct authority
  ref。`push` 在触达任何 Remote 读写前必须机械消费当前完整 Work Item/Issue/SHA/attempt 的 exact ref/blob（安全
  Reviewer identity、`APPROVED`、非空 Evidence）；ref 不由调用方提供，Work Item Markdown 不是授权源，旧 unrestricted push 保持
  `BLOCKED`。attempt 仅选择同一 SHA 的等价审计记录；只有新 Commit/SHA 使授权失效。随后前后核对精确 Remote、Branch
  和 SHA，禁止 Force Push、隐式 Fork、覆盖历史或向默认分支直接 Push；
- 交付 Provider 必须由目标 Repository 来源和当前 preflight 选择，不固定为 GitHub 或其他单一 Provider；
  PR/MR 默认创建为 Draft，并关联精确 Issue、Head、Base 和 SHA；已有匹配对象时检查复用，不重复创建；
- required CI 必须来自当前 PR Head SHA 的真实 Provider 结果；失败进入 Troubleshooting 修复循环，
  pending、未知、空结果或旧 SHA 结果均不得当作 `PASS`；
- Independent Review、CI 或 Formal Testing 导致实现变化时，返回 Developer 重新本地验证、Commit 和
  Independent Review；新 SHA 使旧 Review、CI 与 Testing Evidence 失效；
- Review、测试或 CI 的阻塞性结果未解决前不得推进；只有本地 SHA = 远端 SHA = PR Head SHA、
  required CI `PASS`、独立 Review `APPROVED`、Formal Testing `PASS` 且无阻塞项时才可标记 `READY_TO_MERGE`；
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
