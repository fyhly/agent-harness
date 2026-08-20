# 需求（Requirement）

本目录只保存新增或改变用户、业务能力的 Work Item。本文件是 Requirement 的身份、目录、渐进创建、状态和
父子归属的唯一正式来源；通用分类与分支边界见 [`work/README.md`](../README.md)，正文格式使用相应
[模板](../../.agents/templates/README.md)。普通缺陷、线上事故、保持行为不变的技术债和例行维护不得归入本目录。

## 身份与兼容性

新对象使用以下格式：

- Requirement：`REQ-<YYYYMMDD>-<slug>`；目录为 `work/requirements/<REQ-ID>/`。
- Milestone：`MS-<YYYYMMDD>-<slug>`；目录为 `milestones/<MS-ID>/`，主记录为 `README.md`。
- Issue：`ISSUE-<YYYYMMDD>-<slug>`；文件为 `issues/<ISSUE-ID>.md`。
- Plan：不分配新 ID，复用 Issue ID；文件为 `plans/<ISSUE-ID>.md`。
- Release：`REL-<YYYYMMDD>-<slug>`；文件为 `release/<RELEASE-ID>.md`。

`YYYYMMDD` 必须是对象创建日的有效日历日期。`slug` 必须是非空小写 kebab-case，只使用 ASCII 字母、数字
和单连字符。完整 ID 在父 Requirement 内唯一，创建后日期、slug、路径和引用均不可变。Issue 的 Branch topic
只取 Issue slug，不包含 `ISSUE-` 和日期段。

本规范生效前已经存在的旧 `REQ-<SEQUENCE>` Requirement、Issue、Plan 或其他子产物保持原 ID、目录、
引用和兼容结构，不迁移、不重命名、不删除或改写其 `status.yaml`。续接旧对象时仍从 `status.yaml` 读取
身份和生命周期状态，并遵循 [`work/README.md`](../README.md#statusyaml-通用契约) 的旧模型契约；仅新日期型
对象使用本节格式和下述 Markdown 状态来源。

## 新日期型 Requirement 目录模型

```text
work/requirements/<REQ-ID>/
├── requirement.md
├── solution.md                         # 方案形成时
├── decisions.md                        # 有真实决定时
├── milestones/
│   └── <MS-ID>/
│       └── README.md
├── issues/
│   └── <ISSUE-ID>.md
├── plans/
│   └── <ISSUE-ID>.md
└── release/                            # 有真实发布范围时
    └── <RELEASE-ID>.md
```

上述树仅描述新日期型 Requirement 的合法位置，不表示必须一次创建。新日期型 Requirement 不得创建
`status.yaml`、占位文件或空目录；旧 `REQ-<SEQUENCE>` 保留其既有 `status.yaml` 和兼容结构。

## 新日期型 Requirement 的渐进创建

以下规则仅适用于新日期型 Requirement，其他四类及旧 Requirement 的创建结构不受影响。按真实进度停在
最早够用的步骤：

1. Intake 确认归类为 Requirement 后，只创建 `<REQ-ID>/requirement.md`。
2. 形成总体方案时创建 `solution.md`。
3. 需要组织已确认范围和依赖时，创建 `milestones/<MS-ID>/README.md`；`milestones/` 随首个 Milestone 创建。
4. Milestone 可执行范围明确时，在根级 `issues/` 创建 Issue；Issue 开始 Development 前，在根级 `plans/`
   创建唯一同名 Plan。对应目录随首个真实对象创建。
5. 出现 Requirement 范围内真实决定时创建或更新 `decisions.md`。
6. 只有存在真实发布范围并进入发布流程时才创建 `release/` 和 Release 记录。

新日期型 Requirement 不得为了“完整结构”预建 Solution、Milestone、Issue、Plan、Decision、Release、目录
或状态文件。缺少后续产物表示尚未进入相应阶段，不等于结构错误；该规则不改变旧 Requirement 的兼容结构。

## 文件职责与状态来源

新日期型 Requirement 及其子对象的当前状态由各自主 Markdown 元数据字段提供，不设聚合状态文件。旧
`REQ-<SEQUENCE>` 对象继续以既有 `status.yaml` 为身份和生命周期状态的唯一正式来源：

| 对象 | 正式来源 | 正式内容 |
| --- | --- | --- |
| Requirement | `requirement.md` | 身份、状态、问题、期望结果、范围、非目标、验收标准、约束和风险 |
| Solution | `solution.md` | 方案状态、版本/确认、总体设计、Milestone 依赖和实施边界 |
| Milestone | `milestones/<MS-ID>/README.md` | 身份、状态、目标、依赖、Issue 清单和完成证据 |
| Issue | `issues/<ISSUE-ID>.md` | 身份、状态、唯一 Milestone 归属、执行边界、依赖和验收标准 |
| Plan | `plans/<ISSUE-ID>.md` | 状态、对应 Issue、方案、测试、迁移、回滚和完成定义 |
| Decision | `decisions.md` | Requirement 范围内已确认决定及 Evidence |
| Release | `release/<RELEASE-ID>.md` | 状态、范围、Artifact、环境 Gate 和发布后 Evidence |

Requirement 生命周期状态为 `DRAFT | READY | IN_PROGRESS | BLOCKED | DONE | CANCELLED`。Milestone、Issue、
Plan 和 Release 使用其适用 Workflow/模板定义的状态；若状态来源之间冲突，按
`Requirement → Solution → Milestone → Issue → Plan` 的归属关系定位对象，不得用父级状态覆盖子级事实，
也不得用子级结果自动推断父级完成。

`PASS`、`FAIL`、`ASK_HUMAN`、`NOT_CONFIGURED`、`LOCAL_READY`、`READY_TO_MERGE`、`RELEASED` 和
`ROLLED_BACK` 是适用 Gate、Workflow、Issue 或 Release 结果，不自动成为 Requirement 状态。未知事实写
`UNKNOWN`；外部能力 `NOT_CONFIGURED` 时，依赖它的对象保持 `BLOCKED`，不能写成成功。

## 新日期型 Requirement 的父子关系

以下逻辑归属仅适用于新日期型 Requirement：

```text
Requirement → Solution → Milestone → Issue → Plan
```

1. 一个 Requirement 最多有一个当前 `solution.md`；Solution 描述该 Requirement 的总体方案和 Milestone
   依赖图。
2. Milestone 直接属于 Requirement。其 README 必须引用 Requirement 和 Solution，并列出依赖 Milestone 及
   归属 Issue。
3. Issue 逻辑上属于且只属于一个 Milestone，但为便于跨 Milestone 检索，文件保持在 Requirement 根级
   `issues/`，不放进 Milestone 目录。Issue 必须引用 Requirement、唯一 Milestone 和对应 Plan；Milestone
   README 必须反向列出该 Issue。
4. Plan 逻辑上属于其同名 Issue，也保持在 Requirement 根级 `plans/`。Plan 必须引用同一 Requirement、
   Milestone 和 Issue；不得出现无同名 Issue 的 Plan，也不得让一个 Plan 对应多个 Issue。
5. Decision 和 Release 直接属于 Requirement。Release 必须列出纳入范围的 Milestone 和 Issue；没有真实
   发布时不创建 Release。

禁止在 Requirement 外创建全局 `milestones/`、`issues/`、`plans/`、`release/` 或 `releases/`，也禁止把
Issue/Plan 嵌入 Milestone 目录。归属证据不足或双向引用冲突时返回 `BLOCKED`，不得猜测或移动对象。

## 就绪与完成

进入 `READY` 前，必须明确业务结果、目标行为、范围、非目标、可测试验收标准和待决产品行为，并通过
[Definition of Ready](../../.agents/policies/definition-of-ready.md)。只有必需 Milestone 和 Issue 完成、依赖
关闭，且端到端业务场景或等价验收验证有证据时，才可按
[Definition of Done](../../.agents/policies/definition-of-done.md) 在 `requirement.md` 标记 `DONE`。

## 一致性检查

创建或修改 Requirement 后至少确认：

1. 新 ID、日期、slug、目录和对象元数据一致，旧对象未迁移或重命名；
2. 新日期型 Requirement 不存在 `status.yaml`、占位文件或无真实内容的预建目录；旧 `REQ-<SEQUENCE>`
   保留并检查既有 `status.yaml` 和兼容结构；
3. 新日期型 Requirement 的每个 Issue 只引用一个 Milestone，且该 Milestone 反向列出它；
4. 新日期型 Requirement 的每个 Plan 都有同名 Issue，并引用相同 Requirement 和 Milestone；
5. 新日期型 Requirement 从对象自己的 Markdown 读取状态；旧 `REQ-<SEQUENCE>` 从既有 `status.yaml` 读取
   身份和生命周期状态；完成或 Gate 结论均有当前 Evidence；
6. `master` 不包含真实 Work Item，业务分支可跟踪本业务 Requirement。

没有真实请求与证据时，不在本目录创建 Work Item 实例。
