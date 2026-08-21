# Issue：<标题>

## 元数据

- ID：`<新日期型 Requirement 使用 ISSUE-YYYYMMDD-slug；旧 Requirement 与其他四类使用 ISSUE-至少三位序号-slug>`
- 父 Work Item：`<父级主记录相对链接>`
- Work Item 类型：`<Requirement|Bug|Incident|Tech Debt|Maintenance>`
- Milestone：`<新日期型 Requirement 的唯一 Milestone README 相对链接；旧 Requirement 与其他四类填 NONE>`
- Plan：`<../plans/<同一 ISSUE-ID>.md 相对链接或 PENDING>`
- Target 类型：`<workspace|service；必须且只能选择一个>`
- Service ID：`<Target=service 时填写一个已确认 service-id；Target=workspace 时填 NOT_APPLICABLE>`
- 状态：`<DRAFT|READY|IN_PROGRESS|BLOCKED|LOCAL_READY|READY_TO_MERGE|DONE|CANCELLED>`
- Owner：`<负责人或 UNKNOWN>`

本 Issue 文件是 Issue 当前状态的权威来源；Gate 或 Workflow 结果不会自动改写状态，状态变化必须由当前 Evidence 支持。新日期型 Requirement Issue 只能归属一个 Milestone；变更归属时必须同步更新两个 Milestone 的 Issue 清单和依赖 Evidence。旧 Requirement 与其他四类不使用 Milestone。

## 目标

<描述可独立交付、测试和 Review 的结果。>

## 背景与 Evidence

- 背景：`<父级背景和已确认决定>`
- 输入版本：`<父 Work Item，以及适用的 Solution / Milestone 的 Revision、Digest、Commit 或 UNKNOWN>`
- Evidence：`<可验证引用或 UNKNOWN>`

## 范围

### 范围内

- `<包含的模块或行为>`

### 范围外

- `<明确排除项>`

## 验收标准

1. `<Issue 级可观察结果>`

## 依赖

- depends_on：`<Issue ID 列表、NONE 或 UNKNOWN>`
- 接口或契约：`<引用、NONE 或 UNKNOWN>`
- 依赖版本 Evidence：`<引用或 UNKNOWN>`

## 角色

- Developer Owner：`<一个执行实例、人员或 UNKNOWN>`
- Independent Reviewer：`<不同执行实例、人员或 UNKNOWN>`
- Tester：`<不同执行实例、人员或 UNKNOWN>`

## 测试与风险

- 必需测试：`<层级、场景或 UNKNOWN>`
- 回归要求：`<要求或 NONE>`
- 风险：`<风险或 UNKNOWN>`
- 回滚要求：`<要求、NONE 或 UNKNOWN>`

## 交付 Evidence

- Target 结果：`<Target 类型、Target ID、Repository、Branch、Worktree 与 Gate Evidence>`
- 决定或 ADR：`<相对链接或 NONE>`
- Local Verify：`<命令、结果与时间或 NOT_RUN>`
- Commit：`<完整 SHA 或 NOT_CREATED>`
- Independent Review：`<安全 Reviewer identity、APPROVED|CHANGES_REQUESTED|BLOCKED、Head SHA、attempt、非空证据或 NOT_RUN；此处仅为非权威投影，Push authorization 由 Git Delivery canonical Git blob + derived direct authority ref 持有；attempt 仅为同 SHA 审计选择器>`
- Push：`<Remote、Branch、远端 SHA、时间、结果或 NOT_RUN>`
- PR / CI：`<编号、URL、Head SHA、Provider Evidence 或 NOT_RUN>`
- Formal Testing：`<Tester、Head SHA、命令/结果引用或 NOT_RUN>`
- Merge：`<人工决定与 Merge Commit Evidence 或 NOT_RUN>`
- Release：`<相对链接、NOT_APPLICABLE 或 NOT_CREATED>`
- 合并就绪门禁：`<READY_TO_MERGE、BLOCKED 或 NOT_EVALUATED；附同一 SHA 的证据>`

Review、Testing、Merge 或 Release 未实际完成时不得记录为成功；代码或绑定版本变化后，旧 Evidence 必须标记失效并重新执行适用 Gate。

## 交接

- 当前结果：`<结果或 PENDING>`
- 阻塞项：`<阻塞项或 NONE>`
- 下一角色：`<角色或 UNKNOWN>`
