# 角色（Roles）

角色（Role）定义当前阶段的职责、输入、输出和交接，不绑定人工、Agent 或 Provider。角色不是长期身份；切换角色必须按 [Collaboration](../policies/collaboration.md) 保留分派版本、输入、输出和证据，且不得破坏 Reviewer/Tester 独立性。

## 角色清单

| 角色 | 核心职责 |
| --- | --- |
| [负责人（Owner）](owner.md) | 对 Work Item 范围、优先级、验收和状态负责 |
| [分析者（Analyst）](analyst.md) | 澄清问题、范围和验收标准 |
| [架构师（Architect）](architect.md) | 处理架构边界、方案与重要技术决策 |
| [计划者（Planner）](planner.md) | 拆分问题单（Issue）并形成可执行方案（Plan） |
| [协调者（Coordinator）](coordinator.md) | 编排分派、Gate、调度状态和 Handoff |
| [开发者（Developer）](developer.md) | 作为 Issue 唯一写入 Owner 按方案实现代码和测试 |
| [调试者（Debugger）](debugger.md) | 以证据驱动定位根因和验证修复 |
| [测试者（Tester）](tester.md) | 设计、执行并记录分层验证 |
| [审查者（Reviewer）](reviewer.md) | 独立审查变更与交付证据 |
| [文档维护者（Documenter）](documenter.md) | 维护正确的权威来源（Source of Truth） |

## 通用规则

1. 只基于已确认事实和可验证 Evidence 工作；未知内容明确标为 `UNKNOWN`。
2. Role、executor/assignee 与 Provider 分别记录；人工执行者不是 Provider。
3. 超出职责的工作必须 Handoff，不得以角色切换规避 Policy 或 Gate。
4. 产品行为、范围、破坏性变更、核心数据模型、服务边界、关键基础设施或生产风险需要决策时，返回 `ASK_HUMAN`。
5. 外部能力未配置时保留 `NOT_CONFIGURED` Evidence，并将依赖该能力的推进状态置为 `BLOCKED`。
6. 一个 Issue 同一时刻只有一个 Developer Owner；Developer、Reviewer 和 Tester 必须由相互独立的执行实例承担。
7. 多角色分派、Task Packet、Handoff、版本失效和 reassign 必须遵守
   [Collaboration](../policies/collaboration.md)。
8. 使用独立 Agent 承担角色时还必须遵守
   [Subagent Coordination](../policies/subagent-coordination.md)；角色定义本身不授权启动 Subagent。
