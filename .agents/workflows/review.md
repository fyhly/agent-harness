# 评审工作流（Review）

## 目的

通过开发者自审和独立 Reviewer 检查范围、正确性、测试、风险、文档与交付安全，
形成可追溯结论。实现者的自我声明不能代替独立 Review。

## 输入

- 父 Work Item、[Issue](../templates/issue.md)、[Plan](../templates/plan.md) 和验收标准；
- 完整变更集、测试/验证证据、迁移与回滚方案；
- 相关 Decision、ADR、Source of Truth 和已知风险；
- Provider 状态、已有 Review 意见和修复记录。

## 流程

1. 实现者先自审：核对范围、Plan 偏差、错误处理、测试、数据/安全、文档和秘密泄露。
2. 独立 Reviewer 阅读父级目标、Plan 和完整变更，不只依赖实现摘要。
3. 检查正确性、边界条件、回归风险、测试充分性、迁移/回滚和
   [Delivery Safety](../policies/delivery-safety.md)。
4. 每条审阅问题记录具体位置、证据、影响和必需修复；区分阻塞项与非阻塞建议。
5. 有阻塞项时输出 `CHANGES_REQUESTED`，实现者修复并重新运行受影响及分层测试。
6. 独立 Reviewer 复审修复和新证据；不得因旧版本通过而批准新变更。
7. 无阻塞项且 [Definition of Done](../policies/definition-of-done.md) 的适用条件有证据时输出 `APPROVED`。

## 输出

- 自审清单和独立 Review 结论；
- 审阅问题、位置、证据、影响、修复与复审状态；
- 测试/验证证据及未解决风险；
- `APPROVED`、`CHANGES_REQUESTED` 或 `BLOCKED`，不输出无证据批准。

## 推进条件

- Reviewer 应独立于实现工作；不可用时明确 `BLOCKED`，不以第二次自审冒充；
- 所有阻塞性审阅问题修复并重新验证后才能批准；
- Review 发现重大产品/架构决策时遵循 [Human Decision](../policies/human-decision.md)；
- PR/CI 等外部结果遵循 [Provider Status](../policies/provider-status.md)。

## 失败状态

- `CHANGES_REQUESTED`：存在可修复的阻塞性审阅问题；返回 Development，再测试和复审。
- `BLOCKED`：缺少完整 diff、Plan、验证证据、独立 Reviewer 或必需决策。
- `ASK_HUMAN`：审阅问题涉及产品行为、范围、破坏性变更、架构或重大风险取舍。
- `NOT_CONFIGURED`：PR/Review/CI Provider 未配置；能力返回该状态，依赖它的 Review Gate 为 `BLOCKED`。
