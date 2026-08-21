# 需求交付工作流（Requirement Delivery）

## 目的

作为 Intake 后 Requirement 的唯一入口，形成需求包、取得人工确认、调度实施并完成 Requirement；目录、
Gate 与下游交付细节只引用各自正式来源，不在本文件重复定义。Implementation Delivery 开始前，Main Agent
可按 Owner、Analyst、Architect、Planner 或 Documenter 角色契约直接撰写/协调需求与规划产物；进入该阶段后
立即切换为只编排边界，不再写实现文件。

## 输入

- Intake 已唯一归类为 Requirement 的原始请求与证据；
- 按 [`work/requirements/README.md`](../../work/requirements/README.md) 管理的 Requirement 需求包；
- 当前人工决定、依赖状态、Provider Evidence 和已完成交付 Evidence。

## 唯一四步流程

1. **创建需求包**：按 [Requirement 目录规范](../../work/requirements/README.md) 渐进创建并完善
   Requirement、Solution、Milestone 和 Issue；对每个 Issue 调用并遵循现有
   [Planning](planning.md) 形成同名 Plan，只创建当前阶段有真实内容的对象。检查
   [Definition of Ready](../policies/definition-of-ready.md)，缺失事实或决定时停在本步。
2. **等待人工确认**：向用户提交完整需求包的目标、范围、非目标、验收标准、Solution、Milestone/Issue
   依赖、风险和未决项。首次确认与范围、验收标准、Solution、依赖图或关键风险实质变更后的重新确认均按
   [Human Decision](../policies/human-decision.md) 执行：决定前返回 `ASK_HUMAN` 并阻塞受影响范围，决定后
   记录决定、理由和影响再继续。该确认不授权 Merge，也不替代每次 Production Approval。
3. **调用 Implementation Delivery**：从 Solution 和 Milestone/Issue 正式记录读取 `depends_on`；只选择
   所有依赖已完成且自身已就绪的 Milestone，并在其中只调度依赖已完成的 Ready Issue。按记录的执行方式和
   写入边界形成可并行批次，逐个调用 [Implementation Delivery](implementation-delivery.md)；Testing 由
   Implementation Delivery 编排，本流程不重复
   定义。未满足依赖的对象保持 `BLOCKED`，不得以列表顺序、父级状态或推断代替依赖 Evidence。任何实质
   变更按第二步重新确认。
4. **完成 Requirement**：汇总必需 Milestone 与 Issue 的完成和依赖关闭 Evidence，完成端到端业务场景或
   等价验收验证、文档一致性检查与剩余风险处理；仅在
   [Definition of Done](../policies/definition-of-done.md) 对 Requirement 返回 `PASS` 后，将其正式状态标记为
   `DONE`。否则保留真实状态并回到相应上游步骤。

## 输出

- 已确认版本的 Requirement 需求包及确认记录；
- 基于 Milestone/Issue `depends_on` 的 Ready 批次、阻塞项和 Implementation Delivery 结果；
- Requirement DoD Evidence、最终状态、剩余风险和下一动作。

## 失败状态

- `ASK_HUMAN`：需要首次确认、实质变更重新确认，或存在必须由用户决定的冲突；受影响范围保持 `BLOCKED`。
- `BLOCKED`：DoR、依赖、Plan、执行者、Provider 或 DoD Evidence 不完整；列出解除条件。
- `FAIL`：Implementation Delivery 或验收验证失败；返回对应步骤修复，不跳过依赖或 Gate。
- `NOT_CONFIGURED`：所需能力未配置；依赖该能力的步骤保持 `BLOCKED`，不得解释为成功。
