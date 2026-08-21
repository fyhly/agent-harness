# 评审工作流（Review）

## 目的

通过开发者自审和独立 Reviewer 检查范围、正确性、测试、风险、文档与交付安全，
形成可追溯结论。实现者的自我声明不能代替独立 Review。

## 输入

- 父 Work Item、[Issue](../templates/issue.md)、[Plan](../templates/plan.md) 和验收标准；
- Development 产生的 `LOCAL_READY`，以及精确 Repository、Issue Worktree、Branch 和本地 HEAD；
- 完整变更集、测试/验证证据、迁移与回滚方案；
- 相关 Decision、ADR、Source of Truth 和已知风险；
- Provider 状态、已有 Review 意见和修复记录。

## 流程

1. 复核 `LOCAL_READY` 的范围、Plan、本地验证、开发者自审和本地 Commit SHA；缺失时返回 Development。
2. Push 前由独立 Reviewer 阅读父级目标、Plan、该 SHA 的完整 diff 和验证证据，检查正确性、边界、
   回归风险、测试、注释、迁移/回滚和 [Delivery Safety](../policies/delivery-safety.md)。
3. 每条问题记录位置、证据、影响和必需修复。`CHANGES_REQUESTED` 固定进入：

   ```text
   Fix → Local Verify → Commit → Independent Review
   ```

   Reviewer 必须复审新 SHA，不得以旧批准、普通 Comment 或实现者再次自审替代。
4. `APPROVED` 后调用 [Git Delivery](../skills/git-delivery/SKILL.md) 非 Force Push 同一 SHA；再按目标
   Repository 来源和当前 preflight 选择匹配的交付 Provider，创建或检查唯一 Draft PR/MR。GitHub 目标使用
   [GitHub Delivery](../skills/github-delivery/SKILL.md)。
5. 获取当前 PR Head SHA 的 required CI，并执行 Formal Testing。任一失败进入 Troubleshooting 与
   Development；修复后重新 Local Verify → Commit → Independent Review → Push，新 SHA 使旧 Review、
   CI 与 Testing Evidence 失效。
6. 聚合检查本地/远端/PR SHA、required CI、Independent Review、Formal Testing 和未解决阻塞项；全部
   针对同一 SHA 且通过后输出 `READY_TO_MERGE`。

## 输出

- 自审清单和独立 Review 结论；
- Commit、Independent Review、Push、Draft PR、required CI、Formal Testing 与 Head SHA 关联证据；
- 审阅问题、位置、影响、修复、测试、CI 与复审状态；
- `READY_TO_MERGE`、`CHANGES_REQUESTED`、`FAIL` 或 `BLOCKED`，不输出无证据批准。

## 推进条件

- Reviewer 应独立于实现工作；不可用时明确 `BLOCKED`，不以第二次自审冒充；
- 所有阻塞性审阅问题修复并重新验证后才能批准；
- `READY_TO_MERGE` 要求本地 Commit SHA = 远端 Head SHA = PR Head SHA、PR 关联正确、required CI 与
  Formal Testing `PASS`、Independent Review `APPROVED` 且无未解决阻塞项；
- `READY_TO_MERGE` 只是 Gate 结果，不代表 Merge 批准；Agent 不执行 Merge、自动合并或 Force Push；
- Review 发现重大产品/架构决策时遵循 [Human Decision](../policies/human-decision.md)；
- PR/CI 等外部结果遵循 [Provider Status](../policies/provider-status.md)。

## 失败状态

- `CHANGES_REQUESTED`：存在可修复的阻塞性审阅问题；返回 Development，再测试和复审。
- `FAIL`：required CI 或 Review 失败；保留本次 SHA 的真实证据并进入对应修复循环。
- `BLOCKED`：缺少完整 diff、Plan、验证证据、独立 Reviewer、必需决策或可信 Provider 结果。
- `ASK_HUMAN`：审阅问题涉及产品行为、范围、破坏性变更、架构或重大风险取舍。
- `NOT_CONFIGURED`：PR/Review/CI Provider 未配置；能力返回该状态，依赖它的 Review Gate 为 `BLOCKED`。
