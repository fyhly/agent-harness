# 工作流（Workflows）

本目录定义 Agent 在每个阶段如何把输入转化为可验证输出。Workflow 负责顺序和状态；必须遵守
[`../policies/`](../policies/README.md)，产物格式由 [`../templates/`](../templates/README.md) 定义。

## 工作流总览

纯 Repository 接入是独立的 Workspace 基础操作：

```text
用户确认 Service + Repository
→ services.yaml
→ Repository Onboarding
→ repos/<service>
→ docs/runbooks/<service>-deployment.md
→ PASS | BLOCKED
```

它不创建 Work Item，也不进入开发或发布链。其他实施任务先经 Intake 唯一分类；Requirement 使用
Requirement Delivery，其他四类继续使用各自类型 Workflow：

```text
Intake
├─ Requirement → Requirement Delivery
│  1. 创建需求包
│  2. 等待人工确认
│  3. 对每个就绪 Issue 调用 Implementation Delivery
│  4. 完成 Requirement
└─ Bug | Incident | Tech Debt | Maintenance → 各类型 Workflow
   → 类型专属分析（Incident 先止血；Bug 先复现并确认根因）
   → Planning → 对每个就绪 Issue 调用 Implementation Delivery

Implementation Delivery
→ Development ↔ Troubleshooting
→ Developer 本地验证与 Self Review → LOCAL_READY
→ 本地 Commit SHA → Independent Review
→ APPROVED → Push → Draft PR → required CI → Formal Testing
→ READY_TO_MERGE → 人工 Merge 决定与已验证默认分支 Commit
→ Build Once → 同一 Artifact Digest
→ Daily → Staging → 本次 Production 人工批准
→ Production → 发布后验证与稳定观察窗
→ RELEASED | ROLLED_BACK | FAIL | BLOCKED
```

Requirement 的确认不授权 Merge，也不替代每次 Production Approval。Documentation Maintenance 贯穿所有阶段。

## 索引

| Workflow | 职责 |
| --- | --- |
| [Repository Onboarding](repository-onboarding.md) | 按极简 Service 配置同步已有 Repository，并生成有 Evidence 的部署 Runbook |
| [Intake](intake.md) | 将请求唯一归类为五类 Work Item 之一 |
| [Requirement Delivery](requirement-delivery.md) | Requirement 需求包、人工确认、依赖调度、Implementation Delivery 调用与 DoD 的唯一四步流程 |
| [Requirement 兼容入口](requirement.md) | 将既有 Requirement Workflow 链接转到 Requirement Delivery，不再定义第二套流程 |
| Implementation Delivery（预定入口 `.agents/workflows/implementation-delivery.md`） | 承接已确认且依赖就绪的 Issue 实施与交付；由对应独立 Issue 提供 |
| [Bug](bug.md) | 以证据、复现、根因和回归测试修复普通缺陷 |
| [Incident](incident.md) | 先止血和恢复，再完成根因、永久修复和复盘 |
| [Tech Debt](tech-debt.md) | 在保持约定行为的前提下减少工程债务 |
| [Maintenance](maintenance.md) | 依赖、Runtime、配置和例行工程维护 |
| [Planning](planning.md) | 将父 Work Item 拆为可独立交付的 Issue 和 Plan |
| [Development](development.md) | 在 Issue 级隔离区实现代码与测试 |
| [Implementation Delivery](implementation-delivery.md) | 由 Main Agent 只编排独立实现、Review、测试、人工 Merge 与适用发布闭环 |
| [Troubleshooting](troubleshooting.md) | 用证据驱动的受限循环定位并修复根因 |
| [Review](review.md) | 开发者自审、独立 Review、修复和复审 |
| [Testing](testing.md) | 在 Review `APPROVED` 后按三级范围与四级环境执行版本绑定的 Formal Testing |
| [Documentation Maintenance](documentation-maintenance.md) | 路由并维护正式 Source of Truth |
| [Promotion](promotion.md) | 以同一 Artifact 逐级通过环境 Gate |
| [Release](release.md) | 验证 Production 结果并关闭 Release |

## 通用约定

每个 Workflow 明确定义目的、输入、流程、输出、推进条件和失败状态。状态语义来自
[策略索引](../policies/README.md)：未知、跳过和未配置都不能解释为成功。

Promotion 和 Release 已接线 Build Once、同一 Artifact、逐级环境 Gate、Production 人工批准、发布后
验证与回滚。GitHub `github-cli` 仍为 `NOT_CONFIGURED`，GitHub 外部交付
Gate 保持 `BLOCKED`；Artifact、Build、Deployment、Environment Testing、Observability 与
Database Read-only Provider 也均为 `NOT_CONFIGURED`，Daily、Staging 和 Production Gate 均为
`BLOCKED`。协议就绪不表示真实发布成功，当前不执行 Production，也不创建占位 Provider 适配器或
伪造 `PASS`。
