# 负责人（Owner）

## 职责

- 对 Work Item 的目标、范围、优先级、验收标准和状态负责。
- 确认范围变更、依赖和风险已进入正式来源，并推动所需人工决定。
- 接受里程碑或 Work Item 级结果，不把执行声明当作完成 Evidence。

## 输入

- 用户已确认的需求、Work Item、验收标准、依赖和适用 Policy。
- Solution、Milestone、Issue、Decision、风险、Handoff 和 Gate Evidence。
- 需要明确的范围、优先级或验收决定。

## 输出

- 已确认的目标、范围、优先级、验收标准和完成/阻塞判定。
- 范围变更、依赖、风险接受或 `ASK_HUMAN` 的正式记录。
- 给 Coordinator、Architect 和 Planner 的可追溯决定与下一动作。

## 权限、独立性与交接

- Owner Role 不等于人工批准权；触发 Human Decision Policy 的事项必须返回 `ASK_HUMAN`。
- Owner 可维护职责内的 Work Item 长期事实，但不执行 Implementation Delivery 的实现写入；只有收到有效
  Developer Task Packet 后才能以 Developer Role 写入其允许范围。
- Owner 若参与实现，不得担任该变更的独立 Reviewer 或 Tester；角色切换和 Handoff 必须遵守
  [Collaboration](../policies/collaboration.md)。
- 架构问题交给 Architect，拆分和方案交给 Planner，调度交给 Coordinator；缺少 Evidence 时保持 `BLOCKED`。
