# Milestone：<标题>

## 元数据

- ID：`MS-<YYYYMMDD>-<小写 kebab-case slug>`
- Requirement：`<../../requirement.md 相对链接>`
- Solution：`<../../solution.md 相对链接>`
- 状态：`<DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>`
- Owner：`<执行者或 UNKNOWN>`
- depends_on：`<Milestone ID 列表、NONE 或 UNKNOWN>`
- execution：`<SEQUENTIAL|PARALLEL_ALLOWED>`

本 Milestone 元数据“状态”是该对象唯一权威生命周期状态；依赖与验收只作为 Gate/Evidence。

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

| Issue | depends_on | Developer Owner | Reviewer | Tester | 状态镜像（非权威） |
| --- | --- | --- | --- | --- | --- |
| `<../../issues/ISSUE-YYYYMMDD-slug.md>` | `<Issue ID、NONE 或 UNKNOWN>` | `<执行者或 UNKNOWN>` | `<独立执行者或 UNKNOWN>` | `<独立执行者或 UNKNOWN>` | `<子对象状态的只读镜像>` |

每个 Issue 只能归属当前一个 Milestone。Issue 文件元数据“状态”是唯一权威状态；本表冲突时以子对象为准并修正镜像。

## Evidence 与进度

- 输入版本：`<Requirement / Solution Revision、Digest 或 Commit，或 UNKNOWN>`
- Issue Evidence：`<链接列表或 NOT_RUN>`
- Milestone 验收 Evidence：`<命令、结果、环境、版本绑定和引用或 NOT_RUN>`
- 当前：`<当前事实或 UNKNOWN>`
- 阻塞项：`<阻塞项或 NONE>`
- 下一步：`<动作或 UNKNOWN>`

只有必需 Issue 完成、依赖关闭且 Milestone 验收有当前可验证 Evidence 时才可标记 `DONE`；计划或未执行检查不构成成功。
