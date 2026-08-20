# Milestone：<标题>

## 元数据

- ID：`MS-<YYYYMMDD>-<小写 kebab-case slug>`
- Requirement：`<../../requirement.md 相对链接>`
- Solution：`<../../solution.md 相对链接>`
- 状态：`<DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>`
- Owner：`<执行者或 UNKNOWN>`
- depends_on：`<Milestone ID 列表、NONE 或 UNKNOWN>`
- execution：`<SEQUENTIAL|PARALLEL_ALLOWED>`

## 目标

<描述该阶段可验收的 Requirement 结果。>

## 范围与验收条件

- 范围：`<包含的能力或边界>`
- 验收条件：`<可观察结果>`
- Requirement 验收映射：`<标准编号或引用>`

## 角色

- Coordinator：`<执行者或 UNKNOWN>`
- Developers：`<执行者列表或 UNKNOWN>`
- Reviewers：`<执行者列表或 UNKNOWN>`
- Testers：`<执行者列表或 UNKNOWN>`

## Issue

| Issue | depends_on | Developer Owner | Reviewer | Tester | 状态 |
| --- | --- | --- | --- | --- | --- |
| `<../../issues/ISSUE-YYYYMMDD-slug.md>` | `<Issue ID、NONE 或 UNKNOWN>` | `<执行者或 UNKNOWN>` | `<独立执行者或 UNKNOWN>` | `<独立执行者或 UNKNOWN>` | `<状态>` |

本清单中的每个 Issue 必须只归属当前一个 Milestone；同一 Issue 不得同时出现在其他 Milestone 的有效清单中。

## Evidence 与进度

- 输入版本：`<Requirement / Solution Revision、Digest 或 Commit，或 UNKNOWN>`
- Issue Evidence：`<链接列表或 NOT_RUN>`
- Milestone 验收 Evidence：`<命令、结果、环境、版本绑定和引用或 NOT_RUN>`
- 当前：`<当前事实或 UNKNOWN>`
- 阻塞项：`<阻塞项或 NONE>`
- 下一步：`<动作或 UNKNOWN>`

只有必需 Issue 完成、依赖关闭且 Milestone 验收有当前可验证 Evidence 时才可标记 `DONE`；计划或未执行检查不构成成功。
