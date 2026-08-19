# 问题单（Issue）：<标题>

## 元数据

- 标识（ID）：`ISSUE-<至少三位序号>-<小写 kebab-case 业务含义>`
- 父工作项：`<相对链接>`
- 工作项类型：`<Requirement|Bug|Incident|Tech Debt|Maintenance>`
- 目标类型（target_type）：`<workspace|service>`
- 服务：`<target_type=service 时填一个已确认 Service；target_type=workspace 时填 NOT_APPLICABLE>`
- 状态：`<DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>`（取值和 Issue/Plan 语义以 [`work/README.md`](../../work/README.md) 为准）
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

- 方案：`<相对链接或 PENDING>`
- 决定或 ADR：`<相对链接或 NONE>`
- 分支（Branch）：`<service：按 Service 约定；workspace：基于 master 的 feature/<issue-topic> 分支>`
- 工作树（Worktree）：`<service：Service Issue Worktree；workspace：NOT_APPLICABLE（不创建 Service Worktree）>`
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
