# 评审工作流（Review）

## 目的

通过开发者自审和独立 Reviewer 检查范围、正确性、测试、风险、文档与交付安全，
形成可追溯结论。实现者的自我声明不能代替独立 Review。

## 触发条件

Development 已完成 `LOCAL_READY`，已有完整变更集和验证证据，且需要 Commit/Push、PR/MR、required CI 或独立
Reviewer 检查时进入 Review；不在此创建新的 Review 入口。

## 输入

- 父 Work Item、[Issue](../templates/issue.md)、[Plan](../templates/plan.md) 和验收标准；
- Development 产生的 `LOCAL_READY`，以及精确 Repository、Issue Worktree、Branch 和本地 HEAD；
- 完整变更集、测试/验证证据、迁移与回滚方案；
- 相关 Decision、ADR、Source of Truth 和已知风险；
- Provider 状态、已有 Review 意见和修复记录。

## 流程

1. 复核 `LOCAL_READY` 的范围、Plan、分层测试和开发者自审证据；缺失时返回 Development。
2. 按授权在精确 Issue Worktree 调用 [Git Delivery](../skills/git-delivery/SKILL.md)，依次完成
   Commit、检查和非 Force Push；记录本地与远端 Head SHA 一致的证据。
3. 按 [Provider Status](../policies/provider-status.md) 进行交付 Provider preflight；根据
   `docs/system/services.yaml` 的实际 Repository 来源和当前 preflight 选择匹配的交付 Provider 能力，再创建或检查唯一的
   Draft PR/MR；PR/MR 必须关联精确 Repository、Issue、Head、Base 和当前 SHA。Provider 未配置或结果不可信时按
   `NOT_CONFIGURED`/`BLOCKED` 停止。
4. 获取本次 PR Head SHA 的真实 required CI。CI 失败时固定进入：

   ```text
   Evidence → Reproduce → Root Cause → Fix → Local Verify → Push → CI Again
   ```

   修复必须走 [Troubleshooting](troubleshooting.md) 与 Development，本地验证后通过 Git Delivery
   Commit 和 Push；新 Push 使旧 CI/Review 证据失效。
5. required CI 通过后，独立 Reviewer 阅读父级目标、Plan、完整 diff 和验证证据，检查正确性、边界、
   回归风险、测试、迁移/回滚和 [Delivery Safety](../policies/delivery-safety.md)。
6. 每条问题记录位置、证据、影响和必需修复；涉及重大产品、架构或风险取舍时按
   [Human Decision](../policies/human-decision.md) 处理。`CHANGES_REQUESTED` 固定进入：

   ```text
   Fix → Tests → Commit → Push → CI → Re-review
   ```

   独立 Reviewer 必须复审当前 SHA，不得以旧批准、普通 Comment 或实现者再次自审替代。
7. 聚合检查远端 SHA、PR、required CI、独立 Review 和未解决阻塞项；全部针对同一 SHA 且通过后，
   输出 `READY_TO_MERGE`。

## 输出

- 自审清单和独立 Review 结论；
- Commit、Push、Draft PR、required CI、Review 与 Head SHA 关联证据；
- 审阅问题、位置、影响、修复、测试、CI 与复审状态；
- `READY_TO_MERGE`、`CHANGES_REQUESTED`、`FAIL` 或 `BLOCKED`，不输出无证据批准。

## 推进条件

- Reviewer 应独立于实现工作；不可用时明确 `BLOCKED`，不以第二次自审冒充；
- 所有阻塞性审阅问题修复并重新验证后才能批准；
- `READY_TO_MERGE` 要求本地 Commit SHA = 远端 Head SHA = PR Head SHA、PR 关联正确、required CI
  `PASS`、独立 Review `APPROVED` 且无未解决阻塞项；
- `READY_TO_MERGE` 只是 Gate 结果，不代表 Merge 批准；Agent 不执行 Merge、自动合并或 Force Push；

## 失败状态

- `CHANGES_REQUESTED`：存在可修复的阻塞性审阅问题，是 Review 专属的可修复结果，不是通用 Workflow 的额外最终状态；返回
  Development，按 Fix → Tests → Commit → Push → CI → Re-review 回路复审当前 SHA。
- `FAIL`：required CI 或 Review 失败；保留本次 SHA 的真实证据并进入对应修复循环。
- `BLOCKED`：缺少完整 diff、Plan、验证证据、独立 Reviewer、必需决策或可信 Provider 结果。
- `ASK_HUMAN`：审阅问题涉及产品行为、范围、破坏性变更、架构或重大风险取舍。
- `NOT_CONFIGURED`：PR/Review/CI Provider 未配置；能力返回该状态，依赖它的 Review Gate 为 `BLOCKED`。
