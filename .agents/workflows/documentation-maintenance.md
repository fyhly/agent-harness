# 文档维护工作流（Documentation Maintenance）

## 目的

接收“记录一下、沉淀一下、保存到项目文档、更新项目知识”等自然语言请求，自动找到正式 Source
of Truth，优先更新已有内容并维护关联一致性。用户不需要提供文件路径。

## 触发条件

用户请求记录、沉淀、保存或更新正式项目文档或项目知识时进入本 Workflow；仅有代码或业务变更时，按适用实施
Workflow 路由。

## 输入

- 用户要记录的事实、决定、设计、操作经验或 Work Item 上下文；
- 现有架构、系统知识、设计文档、RFC、ADR、测试文档、运行手册、Postmortem 和服务内文档；
- 证据来源、适用范围、时效和用户已确认决定；
- 当前改动和可能受影响的引用。

## 流程

1. 分类内容并路由：系统事实 → `docs/system/`，总体架构 → `docs/architecture/`，详细设计 →
   `docs/design/`，讨论提案 → `docs/rfcs/`，重要决策 → `docs/adr/`，测试规范 →
   `docs/testing/`，部署/排障操作 → `docs/runbooks/`，事故长期知识 → `docs/postmortems/`，
   具体 Work Item → `work/<type>/<id>/`，单服务知识 → `repos/<service>/docs/`。
2. 搜索该知识点的现有 Source of Truth 和引用，不要求用户选择文件。
3. 优先更新已有文档；只有不存在合适权威位置时才创建最小新文档。
4. 新事实与现有设计冲突时停止，按 [Human Decision](../policies/human-decision.md) 请求决定，不静默覆盖。
5. 使用 [Decision 模板](../templates/decision.md) 记录 Work Item 决策；长期架构决定使用
   [ADR 模板](../templates/adr.md)。
6. Incident 正文使用 [Postmortem 模板](../templates/postmortem.md) 保存在父 Work Item；
   `docs/postmortems/` 只提炼长期知识，不复制正文。
7. 检查 Workflow、Policy、架构、系统知识和其他关联引用的一致性。
8. 输出通过格式/引用检查的最小文档 diff；在相应交付 Phase 和权限可用时再按授权 Commit，文档 diff、Commit 或
   外部交付动作遵循 [Delivery Safety](../policies/delivery-safety.md) 与 [Provider Status](../policies/provider-status.md)
   的适用规则。

## 输出

- 选定 Source of Truth、路由理由和更新后的文档；
- 证据、适用范围、相关 Decision/ADR 和冲突处理；
- 已检查的关联文档、引用与一致性结果；
- 可提交 diff，或明确的 `BLOCKED`/`ASK_HUMAN` 状态。

## 推进条件

- 不把 `.codex-handoff/` 当作项目正式 Source of Truth 更新；
- 不创建 `final-v2-new.md` 等重复正文，不在多个位置维护同一事实；
- 未验证的系统事实不得写成确定事实；重大冲突必须人工决定；
- Commit/外部交付仅在相应 Phase、权限与本次能力验证均满足时进行。

## 失败状态

- `BLOCKED`：缺少事实证据、文档所有权、写入权限或必要交付能力；保留准备好的更新和解除条件。
- `ASK_HUMAN`：新内容与 Source of Truth 冲突，或存在会改变正式设计的多个合理路由。
- `FAIL`：一致性、链接、格式或关联检查失败；修正文档后重新检查，不提交不一致结果。
- `NOT_CONFIGURED`：必需外部文档或交付 Provider 未配置；能力返回该状态，相关动作保持 `BLOCKED`。
