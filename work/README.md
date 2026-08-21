# Work Item 模型

`work/` 保存业务分支中的真实研发工作上下文。本文件是 Work Item 分类、通用身份、状态和子产物契约的
正式来源；新日期型 Requirement 的特例以 [`requirements/README.md`](requirements/README.md) 为唯一正式来源。
产物字段遵循 [`.agents/templates/`](../.agents/templates/README.md)，推进条件遵循
[`.agents/policies/`](../.agents/policies/README.md)。模板不是实例，不能在 `.agents/` 中保存真实工作项。

## 分支持久化边界

- `master` 只跟踪通用 Agent Harness 规范，不跟踪任何真实 Work Item。
- `feature/<business-id>` 业务分支跟踪该业务的 Work Item、Service 和 Runbook，并持续合入 `master` 的通用规范。
- 不得把业务分支整体反向合回 `master`；向 `master` 交付通用规范时必须排除 `work/` 下的真实实例。
- Git Delivery 的 integrated frozen-tree guard 保护以 `master` 为 Base 的 Workspace Commit，阻止真实
  Work Item 实例进入 `master`；业务分支可正常跟踪本业务的 `work/` 实例，无需 `/work/*` ignore。

## 五类且仅五类

每个 Work Item 必须且只能归入下表一类，不允许增加第六类或同时归入多类。

| 类型 | 分类目录 | 新 ID | 主记录 | 适用目标 |
| --- | --- | --- | --- | --- |
| Requirement | [`requirements/`](requirements/README.md) | `REQ-<YYYYMMDD>-<slug>` | `requirement.md` | 新增或改变用户、业务能力 |
| Bug | [`bugs/`](bugs/README.md) | `BUG-<SEQUENCE>` | `bug.md` | 已有行为偏离明确预期，且不是需要立即止血的线上事故 |
| Incident | [`incidents/`](incidents/README.md) | `INC-<SEQUENCE>` | `incident.md` | 线上中断、降级或需要优先恢复稳定性的事故 |
| Tech Debt | [`tech-debt/`](tech-debt/README.md) | `DEBT-<SEQUENCE>` | `tech-debt.md` | 保持约定外部行为时减少结构性成本或长期工程风险 |
| Maintenance | [`maintenance/`](maintenance/README.md) | `MAINT-<SEQUENCE>` | `maintenance.md` | 依赖、Runtime、配置、证书或例行工程维护 |

分类依据是主要目标和当前影响，不是拟采用的技术方案。分类不清或会改变产品行为、范围或紧急处置时，
按 [人工决策策略](../.agents/policies/human-decision.md) 返回 `ASK_HUMAN`，不得创建临时类型。

## ID 与目录规则

### Work Item

- 新 Requirement 使用 `REQ-<YYYYMMDD>-<slug>`，目录为 `work/requirements/<REQ-ID>/`；完整规则见
  [`requirements/README.md`](requirements/README.md#身份与兼容性)。
- Bug、Incident、Tech Debt 和 Maintenance 使用 `<PREFIX>-<SEQUENCE>` ID；`SEQUENCE` 是至少三位十进制
  数字，目录为 `work/<type>/<WORK-ITEM-ID>-<slug>/`。
- `slug` 只能使用小写 ASCII 字母、数字和单连字符，且不能为空。
- Work Item ID 在工作区内唯一且创建后不可变；同一 ID 不得对应多个目录。
- 旧 `REQ-<SEQUENCE>` 对象保留原 ID、`<REQ-ID>-<slug>/` 目录、`status.yaml` 和兼容结构；不迁移、
  不重命名、不删除状态文件。新 Requirement 不得使用旧格式。

### 通用子产物契约

以下契约适用于 Bug、Incident、Tech Debt、Maintenance 和旧 `REQ-<SEQUENCE>` 对象；新日期型 Requirement
的 Milestone、Issue、Plan 和 Release 规则见分类 README。

| 子产物 | ID / 文件规则 | 唯一性范围 |
| --- | --- | --- |
| Issue | `ISSUE-<SEQUENCE>-<TOPIC>`；文件为 `issues/<ISSUE-ID>.md` | 父 Work Item 内唯一 |
| Plan | 不分配新 ID；文件为 `plans/<ISSUE-ID>.md` | 与同名 Issue 一一对应 |
| Decision | `DEC-<SEQUENCE>`；记录在父级 `decisions.md` | 父 Work Item 内唯一 |
| Release | `REL-<SEQUENCE>`；文件为 `release/<RELEASE-ID>.md` | 父 Work Item 内唯一 |

`SEQUENCE` 是至少三位十进制数字，Issue 的 `TOPIC` 是小写 kebab-case 业务含义。子产物身份由父 Work Item
路径和本地 ID 共同确定；序号与语义后缀创建后不可变，不得仅凭子 ID 跨 Work Item 建立引用。

## 创建结构

- Bug、Incident、Tech Debt 和 Maintenance 创建时必须一次建立对应分类 README 定义的全部必需顶层文件
  和目录，包括 `status.yaml` 以及空的 `issues/`、`plans/`、`release/`；带 ID 的子记录只在有真实内容时创建。
- 旧 `REQ-<SEQUENCE>` 对象继续保留和读取其既有必需结构，不机械补全或迁移。
- 仅新日期型 Requirement 渐进创建，只建立当前阶段需要且有真实内容的文件或目录；不得创建空子目录或
  `status.yaml`，`release/` 只在有真实发布范围时创建。详见
  [`requirements/README.md`](requirements/README.md#新日期型-requirement-的渐进创建)。
- 没有真实请求与证据时，不创建真实、示例或占位 Work Item。

## 父子归属与对应关系

### 通用契约

五类 Work Item 的每个 Issue 必须且只能声明一个 Target：`workspace`，或 `service` 加一个已确认的
`service-id`。禁止同时声明、遗漏 Target，或为 `workspace` 填写 `service-id`；Issue 的 Worktree、Branch、
Commit、Push 与 Review 结果必须回指同一 Target。

Bug、Incident、Tech Debt、Maintenance 和旧 `REQ-<SEQUENCE>` 对象的 Issue、Plan、Decision 和 Release
都是父 Work Item 的子产物，不是全局对象：

1. Issue 位于父级 `issues/`，并在元数据中引用父 Work Item。
2. Plan 与同名 Issue 一一对应，必须反向引用同一 Issue 和父级。
3. Decision 使用父级 `decisions.md` 中唯一的 `DEC-<SEQUENCE>`；长期架构决定另写入 `docs/adr/` 并链接。
4. Release 使用父级 `release/<RELEASE-ID>.md`，必须引用父级和纳入范围的 Issue；没有真实发布记录时
   必需 `release/` 目录保持为空。
5. Issue 在 Planning 期间可以把方案引用写为 `PENDING`；进入 Development Ready 前必须补齐唯一同名 Plan。

### 新日期型 Requirement 特例

新日期型 Requirement 使用 `Requirement → Solution → Milestone → Issue → Plan`。Milestone 位于
`milestones/`；Issue 和 Plan 保持 Requirement 根级集合，但必须通过双向引用逻辑归属于且只归属于一个
Milestone。Plan 复用 Issue ID 并与 Issue 一一对应。Decision 和 Release 直接属于 Requirement。详细规则只在
[`requirements/README.md`](requirements/README.md) 定义。

任何类型都禁止在有效 Work Item 外创建顶层或全局 `milestones/`、`issues/`、`plans/`、`release/` 或
`releases/` 集合。缺少可确定父级的证据时返回 `BLOCKED`，不得猜测归属。

## `status.yaml` 通用契约

本节适用于 Bug、Incident、Tech Debt、Maintenance 和旧 `REQ-<SEQUENCE>` 对象。每个对象根目录必须保留
一个 `status.yaml`，且至少包含：

```yaml
id: <WORK-ITEM-ID>
type: <requirement|bug|incident|tech-debt|maintenance>
title: <非空标题>
status: <DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>
owner: <负责人或 UNKNOWN>
created_at: <YYYY-MM-DD>
updated_at: <YYYY-MM-DD>
```

`id`、`type` 和目录必须一致；日期使用有效 ISO 8601 日历日期，`updated_at` 不得早于 `created_at`。
`status.yaml` 是这些对象当前生命周期状态的唯一正式来源；Markdown 元数据只是可读镜像，不能覆盖 YAML。
旧 Requirement 继续读取该文件，不得因新模型删除或改由 Markdown 取代。

仅新日期型 Requirement 不创建 `status.yaml`，其每个对象的状态来自自身主 Markdown，详见分类 README。

| 状态 | 含义与准入条件 |
| --- | --- |
| `DRAFT` | 已接入但分类字段、证据、范围或验收标准仍在补充 |
| `READY` | 父 Work Item 的 Definition of Ready 已有 `PASS` 证据，可进入正式规划或执行 |
| `IN_PROGRESS` | 至少一个已就绪 Issue 正在执行，或该类型专属响应正在进行 |
| `BLOCKED` | 缺少必要输入、决定、权限、能力或上游结果；阻塞原因与解除条件必须写入相应正文 |
| `DONE` | 分类 DoD、所有必需 Issue、跨 Issue 验证和文档一致性均有 `PASS` 证据 |
| `CANCELLED` | 用户或有权负责人明确取消；原因、决定人和未执行事项已记录 |

`PASS`、`FAIL`、`ASK_HUMAN`、`NOT_CONFIGURED`、`LOCAL_READY`、`RELEASED` 和 `ROLLED_BACK` 是 Gate、
Workflow、Issue 或 Release 结果，不是父 Work Item 的 `status` 值。外部能力 `NOT_CONFIGURED` 时，依赖它的
Work Item 保持 `BLOCKED`，不能写成 `DONE`。

## Work Item 内的正式来源

| 信息 | 正式来源 |
| --- | --- |
| Bug、Incident、Tech Debt、Maintenance 和旧 Requirement 的身份与当前状态 | `status.yaml` |
| 新日期型 Requirement 的身份、目标、范围和状态 | `requirement.md`；子对象状态来自各自主 Markdown |
| Requirement 总体方案和确认状态 | 新模型为 `solution.md` |
| 新 Requirement Milestone 范围、依赖、Issue 清单和状态 | `milestones/<MS-ID>/README.md` |
| Issue 边界、归属、验收标准和依赖 | `issues/<ISSUE-ID>.md` |
| Issue 的技术方案、测试、迁移、回滚与完成定义 | `plans/<ISSUE-ID>.md` |
| Work Item 范围内决定 | `decisions.md`；长期架构决定以所链接 ADR 为准 |
| 发布范围、Artifact、环境 Gate 和发布后证据 | `release/<RELEASE-ID>.md` |

发现同一事实冲突时，先检查当前用户决定和正式来源；不能基于证据消解时返回 `ASK_HUMAN`，不得静默覆盖。
未知事实写 `UNKNOWN`，未配置外部能力写 `NOT_CONFIGURED`，二者都不能解释为成功。

## 文档路由

| 内容 | 正式位置 |
| --- | --- |
| 已验证的系统事实 | `docs/system/` |
| 工作区总体架构 | `docs/architecture/` |
| 详细设计 | `docs/design/` |
| 尚在讨论的方案 | `docs/rfcs/` |
| 工作区或跨服务长期架构决定 | `docs/adr/` |
| 测试规范 | `docs/testing/` |
| 部署与排障操作 | `docs/runbooks/` |
| 跨事故长期知识 | `docs/postmortems/` |
| 具体 Work Item 上下文与子产物 | `work/<type>/<WORK-ITEM-ID>/` 或对应兼容目录 |
| 单服务内部知识 | `repos/<service>/docs/` |

优先更新已有正式来源，不创建重复正文。Incident 的完整复盘只保存在其 `postmortem.md`；
`docs/postmortems/` 只提炼可跨事故复用的长期知识。`.codex-handoff/` 不是项目正式文档写入目标。

## 一致性检查

创建或修改 Work Item 后至少检查：

1. 类型唯一，ID、目录、父级引用和正式状态来源一致；
2. Bug、Incident、Tech Debt、Maintenance 和旧 Requirement 保留有效 `status.yaml` 及分类必需结构；
3. 仅新日期型 Requirement 不创建 `status.yaml` 和空子目录，并从对象 Markdown 读取状态；
4. 新 Requirement 的每个 Issue 只属于一个 Milestone，Milestone 与 Issue 双向引用一致；
5. 每个 Plan 都有同名 Issue，并引用相同父级；
6. `DONE`、Release 或 Gate 结论有当前证据，未知或未配置未被写成成功；
7. 旧对象未因新规范被迁移、重命名、删除状态文件或机械补全。
