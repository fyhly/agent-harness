# ADR-001：以 master 维护通用规则、业务分支承载项目接入

## 元数据

- 状态：`已接受（accepted）`
- 日期：`2026-08-17`
- 决策负责人：`用户与 Agent Harness 维护者`
- 范围：`工作区`
- 权威来源：`docs/adr/ADR-001-business-branch-model.md`

## 背景

Agent Harness 同时保存跨业务通用协议，以及具体业务的 Service 映射和部署 Runbook。若把两类内容都合入
`master`，新增一个业务会改变所有使用者的默认项目集合，并使业务部署知识互相污染。`repos/` 已是被外层
Git 忽略的本地物化目录，不需要通过 Branch 保存。

## 决定

1. `master` 只保存通用规则，`services.yaml` 固定为 `services: {}`，不保存具体 Service Runbook。
2. 每个业务从已验证 `master` 创建长期业务分支，在分支内保存本业务的 Service 映射和 Runbook。
3. 业务分支固定命名为 `feature/<business-id>`，其中 `business-id` 使用小写 kebab-case。
4. Repository Onboarding 在 `master` 拒绝 `onboard` 和非空 Service 配置，不自动猜测或创建业务分支。
5. 通用规则通过独立的 `master` 基线分支人工合入；业务分支定期合入 `master`，不得整体反向合入。

## 已考虑的替代方案

### 所有业务共同使用 master

- 收益：只有一条长期 Branch。
- 成本与风险：业务配置、Runbook 和默认项目集合互相污染。
- 未选择原因：不满足业务隔离目标。

### 每个业务复制一套 Harness Repository

- 收益：隔离彻底。
- 成本与风险：通用规则需要跨 Repository 重复同步，容易漂移。
- 未选择原因：长期维护成本高于 Branch 隔离。

## 后果

### 正面后果

- `master` 始终可以作为无业务数据的通用起点。
- 每个业务独立维护项目配置和部署知识，同时复用同一套协议。

### 负面后果

- 长期业务分支需要定期合入 `master`，并处理真实冲突。

### 未知项或后续行动

- 若长期业务分支数量导致维护成本显著上升，再评估独立配置仓库；当前不预建该抽象。

## 实施与验证

- 必需变更：更新入口、架构、Repository Onboarding Workflow 与 Skill，并增加 `master` 分支门禁。
- 验证：`master` 空配置允许只读检查但拒绝接入；业务分支仍可完成原有接入测试。
- 回滚或迁移：删除门禁并取代本 ADR；业务配置仍保留在对应 Branch，不需要数据迁移。

## 引用

- 证据：`2026-08-17 用户确认“按业务分支模型实施”及“业务接入分支以 feature 开头”`
- 相关决定、方案征求意见稿（RFC）、问题单或方案：`NONE`
- 取代：`NONE`
- 被取代于：`NONE`
