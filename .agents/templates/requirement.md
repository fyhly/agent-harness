# Requirement：<标题>

## 元数据

- ID：`REQ-<YYYYMMDD>-<小写 kebab-case slug>`
- 状态：`<DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>`
- Owner：`<负责人或 UNKNOWN>`
- 创建日期：`<YYYY-MM-DD>`
- 更新日期：`<YYYY-MM-DD>`
- 来源：`<请求或引用>`

本 Requirement 元数据“状态”是该对象唯一权威生命周期状态；确认与完成条件只作为 Gate/Evidence 记录。

## 问题与 Evidence

- 问题：`<存在什么问题、谁受到影响>`
- Evidence：`<可验证引用或 UNKNOWN>`

## 期望结果

<描述可观察的用户或业务结果，不指定尚未确认的实现。>

## 用户与场景

- 用户或参与者：`<参与者或 UNKNOWN>`
  - 场景：`<场景>`
  - 期望结果：`<结果>`

## 范围

### 范围内

- `<包含的行为或边界>`

### 范围外

- `<明确排除项>`

## 验收标准

1. 前提为 `<前置条件>`，当 `<动作>` 时，则 `<可观察结果>`。

## 约束与依赖

- 约束：`<约束或 UNKNOWN>`
- 依赖：`<依赖或 UNKNOWN>`
- 受影响 Service / Workspace：`<已确认目标或 UNKNOWN>`

## 风险

- `<风险或 UNKNOWN>` — 缓解措施：`<措施或 UNKNOWN>`

## 待决问题

- [ ] `<问题或 NONE>`

## 角色

- Requirement Owner：`<执行者或 UNKNOWN>`
- Architect：`<执行者或 UNKNOWN>`
- Coordinator：`<执行者或 UNKNOWN>`

## 引用

- Solution：`<solution.md 相对链接或 PENDING>`
- Decision：`<相对链接或 NONE>`
- Evidence：`<链接、命令输出或其他可验证引用或 UNKNOWN>`
