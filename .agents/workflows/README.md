# 工作流（Workflows）

本目录定义 Agent 在每个阶段如何把输入转化为可验证输出。Workflow 负责顺序和状态；必须遵守
[`../policies/`](../policies/README.md)，产物格式由 [`../templates/`](../templates/README.md) 定义。

## 工作流总览

```text
Intake
→ Requirement | Bug | Incident | Tech Debt | Maintenance
→ 类型专属分析（Incident 先止血；Bug 先复现并确认根因）
→ Planning
→ Development ↔ Troubleshooting
→ Developer Self Review
→ LOCAL_READY
→ Review（后续 Git Delivery 阶段）
→ Promotion
→ Release
```

Documentation Maintenance 贯穿所有阶段。

## 索引

| Workflow | 职责 |
| --- | --- |
| [Intake](intake.md) | 将请求唯一归类为五类 Work Item 之一 |
| [Requirement](requirement.md) | 新需求或新能力的澄清、拆分和验收 |
| [Bug](bug.md) | 以证据、复现、根因和回归测试修复普通缺陷 |
| [Incident](incident.md) | 先止血和恢复，再完成根因、永久修复和复盘 |
| [Tech Debt](tech-debt.md) | 在保持约定行为的前提下减少工程债务 |
| [Maintenance](maintenance.md) | 依赖、Runtime、配置和例行工程维护 |
| [Planning](planning.md) | 将父 Work Item 拆为可独立交付的 Issue 和 Plan |
| [Development](development.md) | 在 Issue 级隔离区实现代码与测试 |
| [Troubleshooting](troubleshooting.md) | 用证据驱动的受限循环定位并修复根因 |
| [Review](review.md) | 开发者自审、独立 Review、修复和复审 |
| [Documentation Maintenance](documentation-maintenance.md) | 路由并维护正式 Source of Truth |
| [Promotion](promotion.md) | 以同一 Artifact 逐级通过环境 Gate |
| [Release](release.md) | 验证 Production 结果并关闭 Release |

## 通用约定

每个 Workflow 明确定义目的、输入、流程、输出、推进条件和失败状态。状态语义来自
[策略索引](../policies/README.md)：未知、跳过和未配置都不能解释为成功。

Phase 2 只定义协议，不创建真实 Work Item，不接 Repo、CI/CD、Deployment、Observability 或其他
外部 Provider，也不执行任何真实外部操作。
