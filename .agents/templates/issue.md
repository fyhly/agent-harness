# 问题单（Issue）：<标题>

## 元数据

- 标识（ID）：`ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>`
- 父工作项：`<相对链接>`
- 工作项类型：`<Requirement|Bug|Incident|Tech Debt|Maintenance>`
- Target 类型：`<workspace|service；必须且只能选择一个>`
- Service ID：`<Target=service 时填写一个已确认 service-id；Target=workspace 时填 NOT_APPLICABLE>`
- 状态：`<状态>`
- 负责人：`<负责人>`

## 目标

<描述可独立交付的服务级结果。>

## 背景

<相关父级背景、证据和已确认决定。>

## 范围

### 范围内

- `<包含的模块或行为>`

### 范围外

- `<明确排除项>`

## 验收标准

1. `<问题单级可观察结果>`

## 接口与依赖

- 上游依赖：`<问题单、服务、NONE 或 UNKNOWN>`
- 下游依赖：`<问题单、服务、NONE 或 UNKNOWN>`
- 接口或契约：`<引用或 NONE>`

## 测试要求

- 必需层级或场景：`<测试要求>`
- 回归要求：`<要求或 NONE>`

## 风险与回滚要求

- 风险：`<风险或 UNKNOWN>`
- 回滚要求：`<要求或 UNKNOWN>`

## 执行引用

- Workspace protocol 结果：`<Target=workspace 时记录 Workspace、Branch、Worktree 或 Gate Evidence；否则 NOT_APPLICABLE>`
- Service 结果：`<Target=service 时记录同一 Service ID 及其交付 Evidence；否则 NOT_APPLICABLE>`
- 方案：`<相对链接或 PENDING>`
- 决定或 ADR：`<相对链接或 NONE>`
- 分支（Branch）：`<引用或 NOT_CREATED>`
- 工作树（Worktree）：`<引用或 NOT_CREATED>`
- 本地提交（Commit）：`<完整 SHA 或 NOT_CREATED>`
- 推送（Push）：`<Remote、Branch、远端 SHA、时间、结果或 NOT_RUN>`
- 拉取请求（PR / MR）：`<编号和 URL、Head、Base、Head SHA 或 NOT_CREATED>`
- 必需 CI：`<当前 Head SHA、检查和 Provider Evidence 或 NOT_RUN>`
- 独立评审（Review）：`<Reviewer、决定、Head SHA、阻塞项和复审证据或 NOT_RUN>`
- 合并就绪门禁：`<READY_TO_MERGE、BLOCKED 或 NOT_EVALUATED；附同一 SHA 的证据>`

## 交接

- 当前证据：`<链接、引用或 NONE>`
- 阻塞项：`<阻塞项或 NONE>`
- 下一角色：`<角色>`
