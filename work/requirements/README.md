# 需求（Requirement）

本目录只保存新增或改变用户、业务能力的 Work Item。分类、ID、状态和子产物通用规则以
[`work/README.md`](../README.md) 为准，正文格式使用
[Requirement 模板](../../.agents/templates/requirement.md)。普通缺陷、线上事故、保持行为不变的技术债
和例行维护不得归入本目录。

## 身份

- Work Item ID：`REQ-<至少三位数字>`。
- 目录：`work/requirements/<REQ-ID>-<slug>/`。
- `status.yaml.type`：`requirement`。
- 主记录：`requirement.md`。

## 必需结构

```text
<REQ-ID>-<slug>/
├── requirement.md
├── analysis.md
├── decisions.md
├── status.yaml
├── issues/
│   └── <ISSUE-ID>.md
├── plans/
│   ├── overview.md
│   └── <ISSUE-ID>.md
└── release/
    └── <RELEASE-ID>.md
```

根级四个文件、三个子目录和 `plans/overview.md` 在实例创建时必需；带尖括号的 Issue、Plan、Release
文件只在有真实子产物时创建。

## 文件职责

| 文件 | 正式内容 |
| --- | --- |
| `requirement.md` | 问题、期望结果、用户场景、范围/非目标、验收标准、约束、风险和已确认影响 |
| `analysis.md` | 基于证据的影响分析、现有架构、候选服务、API/事件/数据变化和未确认项 |
| `decisions.md` | 仅属于该 Requirement 的决定；长期架构决定链接 `docs/adr/` |
| `plans/overview.md` | 验收标准到 Issue 的映射、依赖图、执行顺序与并行边界 |
| `status.yaml` | 当前分类、身份、负责人和生命周期状态 |

不得根据 Repo 名称填写 `analysis.md` 的服务职责或依赖；未确认内容写 `UNKNOWN`。每个 Issue 必须
小、独立、可测试、可审阅，并与同名 Plan 一一对应；同一 Service 可以有多个 Issue。

## 就绪与完成

进入 `READY` 前，必须明确业务结果、目标行为、范围、非目标、可测试验收标准和待决产品行为，并通过
[Definition of Ready](../../.agents/policies/definition-of-ready.md)。只有全部必需 Issue 完成、依赖关闭，
且端到端业务场景或等价验收验证有证据时，才可按
[Definition of Done](../../.agents/policies/definition-of-done.md) 标记 `DONE`。

没有真实请求与证据时，不在本目录创建 Work Item 实例。
