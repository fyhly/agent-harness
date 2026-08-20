# Work Item 模型

`work/` 保存实际研发工作上下文。本文件是 Work Item 分类、身份、父子归属、状态和文档路由的
正式来源（Source of Truth）；产物字段遵循 [`.agents/templates/`](../.agents/templates/README.md)，推进条件遵循
[`.agents/policies/`](../.agents/policies/README.md)。模板不是实例，不能在 `.agents/` 中保存真实工作项。

## 五类且仅五类

每个 Work Item 必须且只能归入下表一类，不允许增加第六类或同时归入多类。

| 类型 | 分类目录 | ID 前缀 | 主记录 | 适用目标 |
| --- | --- | --- | --- | --- |
| Requirement | [`requirements/`](requirements/README.md) | `REQ` | `requirement.md` | 新增或改变用户、业务能力 |
| Bug | [`bugs/`](bugs/README.md) | `BUG` | `bug.md` | 已有行为偏离明确预期，且不是需要立即止血的线上事故 |
| Incident | [`incidents/`](incidents/README.md) | `INC` | `incident.md` | 线上中断、降级或需要优先恢复稳定性的事故 |
| Tech Debt | [`tech-debt/`](tech-debt/README.md) | `DEBT` | `tech-debt.md` | 保持约定外部行为时减少结构性成本或长期工程风险 |
| Maintenance | [`maintenance/`](maintenance/README.md) | `MAINT` | `maintenance.md` | 依赖、Runtime、配置、证书或例行工程维护 |

分类依据是主要目标和当前影响，不是拟采用的技术方案。分类不清或会改变产品行为、范围或紧急处置时，
按 [人工决策策略](../.agents/policies/human-decision.md) 返回 `ASK_HUMAN`，不得创建临时类型。

## ID 与目录规则

### Work Item

- ID 格式为 `<PREFIX>-<SEQUENCE>`；`PREFIX` 只能取上表值，`SEQUENCE` 是至少三位十进制数字。
- 目录名格式为 `<WORK-ITEM-ID>-<slug>`；`slug` 只能使用小写 ASCII 字母、数字和单连字符，且不能为空。
- 规范路径固定为 `work/<type>/<WORK-ITEM-ID>-<slug>/`，目录所属分类必须与 ID 前缀及
  `status.yaml.type` 一致。
- Work Item ID 在工作区内唯一且创建后不可变；目录路径建立引用后不得因标题变化而重命名。
- 不允许使用仅含标题、无 ID 的目录，也不允许同一 ID 对应多个目录。

### 子产物

| 子产物 | ID / 文件规则 | 唯一性范围 |
| --- | --- | --- |
| Issue | `ISSUE-<SEQUENCE>-<TOPIC>`；文件为 `issues/<ISSUE-ID>.md` | 父 Work Item 内唯一 |
| Plan | 不分配新 ID；文件为 `plans/<ISSUE-ID>.md` | 与同名 Issue 一一对应 |
| Decision | `DEC-<SEQUENCE>`；记录在父级 `decisions.md` | 父 Work Item 内唯一 |
| Release | `REL-<SEQUENCE>`；文件为 `release/<RELEASE-ID>.md` | 父 Work Item 内唯一 |

子产物的规范身份由父 Work Item 路径和本地 ID 共同确定；`SEQUENCE` 同样是至少三位十进制数字，Issue
的 `TOPIC` 是小写 kebab-case 业务含义，例如 `ISSUE-001-retry-sandbox-start`。序号与语义后缀在创建后
均不可变；同一 Service 的语义后缀必须在该 Repository 的 Branch 命名空间内唯一。不得仅凭子 ID 跨
Work Item 建立引用。

## 每类实例的必需结构

创建 Work Item 时必须一次建立对应分类 README 定义的全部必需顶层文件和目录：

- [Requirement 结构](requirements/README.md#必需结构)
- [Bug 结构](bugs/README.md#必需结构)
- [Incident 结构](incidents/README.md#必需结构)
- [Tech Debt 结构](tech-debt/README.md#必需结构)
- [Maintenance 结构](maintenance/README.md#必需结构)

`issues/`、`plans/` 和 `release/` 即使暂时没有子记录也必须存在。目录树中的 `<...>.md` 表示子记录的
合法位置，不要求在无真实内容时创建占位实例。除 Requirement 的 `plans/overview.md` 外，不创建无 ID
的 Issue、Plan 或 Release 文件。

## 父子归属与对应关系

Issue、Plan、Decision 和 Release 都是父 Work Item 的子产物，不是全局对象。

1. Issue 必须位于父级 `issues/`，并在元数据中引用该父 Work Item；其父子归属按 `target_type` 区分：
   - `service` Issue 只负责一个已确认 Service，元数据中的 `service` 必须填写该 Service；同一父级、同一
     Service 可以拆多个 Issue。
   - `workspace` Issue 面向 Workspace 本身，元数据中的 `service` 固定为 `NOT_APPLICABLE`，不绑定 Service，
     也不创建 Service Worktree；其分支和工作树字段遵循 Workspace 级规则，不套用 Service 约束。
2. Plan 只能对应一个同名 Issue：`issues/<ISSUE-ID>.md` 与 `plans/<ISSUE-ID>.md` 使用完全相同的
   `<ISSUE-ID>`，Plan 必须反向引用同一 Issue 和父级。`plans/overview.md` 只记录依赖图和全局顺序，
   不替代任何 Issue Plan。
3. Decision 只写入父级 `decisions.md`，每条记录必须包含本地 Decision ID、状态、问题、证据、决定、
   理由和影响；长期架构决定另写入 `docs/adr/`，并由此处链接，不复制 ADR 正文。
4. Release 只写入父级 `release/<RELEASE-ID>.md`，必须引用父级和本次包含的 Issue；未发生发布时保持
   `release/` 为空，不虚构发布记录。
5. Issue 在 Planning 期间可以暂时把方案引用写为 `PENDING`；进入 Development Ready 前必须补齐唯一
   同名 Plan。任何阶段都不允许出现无同名 Issue 的 Plan，也不允许用不同文件名建立模糊对应关系。

禁止创建顶层或全局 `issues/`、`plans/`、`release/`、`releases/` 集合，也禁止在有效父 Work Item
之外保存孤立子产物。发现上述结构时，接入或一致性检查必须拒绝并返回 `FAIL`；缺少可确定父级的证据时
返回 `BLOCKED`，不得猜测归属。

## `status.yaml` 最小契约

每个 Work Item 根目录必须包含一个 `status.yaml`，且至少包含以下字段：

```yaml
id: <WORK-ITEM-ID>
type: <requirement|bug|incident|tech-debt|maintenance>
title: <非空标题>
status: <DRAFT|READY|IN_PROGRESS|BLOCKED|DONE|CANCELLED>
owner: <负责人或 UNKNOWN>
created_at: <YYYY-MM-DD>
updated_at: <YYYY-MM-DD>
```

字段规则：`id`、`type` 和目录必须相互一致；日期使用有效 ISO 8601 日历日期；`updated_at` 不得早于
`created_at`。`status.yaml` 是当前生命周期状态的唯一正式来源，详细证据和历史留在对应
Markdown 产物中，不在 YAML 中复制正文。类型主记录模板中的 ID、标题和状态必须与 `status.yaml`
一致；这些 Markdown 元数据是可读镜像，不能覆盖 YAML 当前值。

| 状态 | 含义与准入条件 |
| --- | --- |
| `DRAFT` | 已接入但分类字段、证据、范围或验收标准仍在补充 |
| `READY` | 父 Work Item 的 Definition of Ready 已有 `PASS` 证据，可进入正式规划或执行 |
| `IN_PROGRESS` | 至少一个已就绪 Issue 正在执行，或该类型专属响应正在进行 |
| `BLOCKED` | 缺少必要输入、决定、权限、能力或上游结果；阻塞原因与解除条件必须写入相应正文 |
| `DONE` | 分类 DoD、所有必需 Issue、跨 Issue 验证和文档一致性均有 `PASS` 证据 |
| `CANCELLED` | 用户或有权负责人明确取消；原因、决定人和未执行事项已记录 |

`PASS`、`FAIL`、`ASK_HUMAN`、`NOT_CONFIGURED`、`LOCAL_READY`、`RELEASED` 和 `ROLLED_BACK`
是 Gate、Workflow、Issue 或 Release 结果，不是父 Work Item 的 `status` 值。外部能力
`NOT_CONFIGURED` 时，依赖它的 Work Item 应保持 `BLOCKED`，不能写成 `DONE`。

## Issue 与 Plan 状态及派生进度

Issue 与 Plan 复用以下六值生命周期状态。本节是两类子产物状态语义和进度规则的唯一权威来源；父 Work Item 的
`status.yaml` 仍只保存父级生命周期状态。

| 值 | Issue 含义 | Plan 含义 |
| --- | --- | --- |
| `DRAFT` | 已从父级拆出，范围或验收标准仍在补充，同名 Plan 未就绪 | 方案正在编写，尚未通过 Development Ready |
| `READY` | Development Ready 已有 `PASS` 证据，可进入实现 | 方案已覆盖技术、测试、迁移、回滚与完成判据 |
| `IN_PROGRESS` | 正在实现或正在 Review 循环中 | 实现期间随偏差更新中 |
| `BLOCKED` | 缺少输入、决定、权限、能力或上游 Issue 结果 | 缺少方案所需证据或依赖结论 |
| `DONE` | 交付实现完成条件已满足 | 方案已被实现覆盖且无未决偏差 |
| `CANCELLED` | 明确取消，理由与未执行事项已记录 | 对应 Issue 取消 |

`LOCAL_READY`、`READY_TO_MERGE`、`PASS`、`FAIL`、`ASK_HUMAN` 和 `NOT_CONFIGURED` 是 Gate 或动作结果，不进入
Issue/Plan 状态字段；它们继续记录在 Issue 的「执行引用」各字段中。`RELEASED` 和 `ROLLED_BACK` 是 Release 结果，
也不进入 Issue/Plan 状态字段。

总进度按父 Work Item 下 `issues/` 中的真实 Issue 实例机械派生：`DONE` Issue 数 / Issue 总数，并可同时按六种状态
分类计数。当前 Issue 由对应的 `issues/<ISSUE-ID>.md` 及其同名 Plan 的正式状态确定；不在 `status.yaml` 中保存当前
Issue 指针、总进度或重复状态。没有 Issue 时记录 Issue 总数为 `0`，不创建占位进度字段。

## Work Item 内的正式来源（Source of Truth）

| 信息 | 正式来源 |
| --- | --- |
| 分类、ID、当前生命周期状态 | `status.yaml`；分类定义以本文件和对应分类 README 为准 |
| 目标、范围、非目标、验收标准和类型专属事实 | 类型主记录及该分类规定的分析、调查、缓解或复盘文件 |
| Issue 边界、服务、验收标准和依赖 | `issues/<ISSUE-ID>.md` |
| Issue 的技术方案、测试、迁移、回滚与完成定义 | `plans/<ISSUE-ID>.md` |
| Work Item 范围内决定 | `decisions.md`；长期架构决定以所链接 ADR 为准 |
| 发布范围、Artifact、环境 Gate 和发布后证据 | `release/<RELEASE-ID>.md` |

发现同一事实冲突时，先检查当前用户决定和正式来源；不能基于证据消解的冲突返回
`ASK_HUMAN`，不得静默覆盖。未知事实写 `UNKNOWN`，未配置外部能力写 `NOT_CONFIGURED`，二者都
不能解释为成功。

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
| 具体 Work Item 上下文与子产物 | `work/<type>/<WORK-ITEM-ID>-<slug>/` |
| 单服务内部知识 | `repos/<service>/docs/` |

优先更新已有正式来源，不创建重复正文。Incident 的完整复盘只保存在其
`postmortem.md`；`docs/postmortems/` 只提炼可跨事故复用的长期知识。`.codex-handoff/` 是实施交接
材料，不是项目正式文档写入目标。

## 分支归属

Work Item 实例进版本控制，但只在其工作分支上；`master` 的 `work/` 只保留五个分类目录与各自 `README.md`。
权威正文见[架构 §3.1](../docs/architecture/agent-engineering-workspace.md)的「Work Item 记录的分支归属」。

三条直接后果：

1. 合入 `master` 的分支不得包含 `work/` 下的实例文件；分支若同时含协议改动与 Work Item 记录，必须拆分。
2. 承载 Work Item 记录的工作分支不可在合并后删除——它是这些记录的唯一版本化位置。
3. Issue 级开发分支的改动合入 `master` 后可以删除该分支，但记录所在的父分支必须保留。

## 一致性检查

创建或修改 Work Item 后至少检查：

1. 类型只有一个，目录、ID、主记录与 `status.yaml` 一致；
2. 所有子产物都位于有效父级，引用能回到该父级；
3. `plans/` 除 `overview.md` 外的每个文件都有同名 Issue，且所有 Development Ready Issue 都有唯一
   同名 Plan；
4. `DONE`、Release 或 Gate 结论都有当前证据，未知或未配置未被写成成功；
5. 相关架构、系统知识、ADR、测试、运行手册和长期文档引用没有冲突或重复正文；
6. 准备合入 `master` 的分支不含 `work/` 下的实例文件。

没有真实请求与证据时，不创建真实、示例或占位 Work Item 目录。
