# 角色（Roles）

角色（Role）定义智能体在当前阶段负责什么、接收什么、产出什么，以及何时交接。角色不是长期身份；同一任务可以切换角色，但每次切换都必须保留输入、输出和证据。

## 角色清单

| 角色 | 核心职责 |
| --- | --- |
| [分析者（Analyst）](analyst.md) | 澄清问题、范围和验收标准 |
| [架构师（Architect）](architect.md) | 处理架构边界、方案与重要技术决策 |
| [计划者（Planner）](planner.md) | 拆分问题单（Issue）并形成可执行方案（Plan） |
| [开发者（Developer）](developer.md) | 按方案实现代码和测试 |
| [调试者（Debugger）](debugger.md) | 以证据驱动定位根因和验证修复 |
| [测试者（Tester）](tester.md) | 设计、执行并记录分层验证 |
| [审查者（Reviewer）](reviewer.md) | 独立审查变更与交付证据 |
| [文档维护者（Documenter）](documenter.md) | 维护正确的权威来源（Source of Truth） |

## 通用规则

1. 只基于已确认事实和可验证证据工作；未知内容明确标为 `UNKNOWN`。
2. 超出职责的工作必须交接，不得以角色切换规避策略（Policy）或关卡（Gate）。
3. 产品行为、范围、破坏性变更、核心数据模型、服务边界、关键基础设施或生产风险需要决策时，返回 `ASK_HUMAN`。
4. 外部能力未配置时保留 `NOT_CONFIGURED` 证据，并将依赖该能力的推进状态置为 `BLOCKED`。
5. 审查者（Reviewer）必须独立于变更作者；没有独立审查时不得自我批准。
6. 使用独立 Agent 承担角色时必须遵守
   [Subagent Coordination](../policies/subagent-coordination.md)；角色定义本身不授权启动 Subagent。
