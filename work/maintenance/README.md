# 维护（Maintenance）

本目录只保存依赖、Runtime、配置、证书和例行工程维护类 Work Item。分类、ID、状态和子产物通用规则
以 [`work/README.md`](../README.md) 为准，正文格式使用
[Maintenance 模板](../../.agents/templates/maintenance.md)。改变用户或业务行为的工作归入 Requirement；
已经造成活跃线上影响的工作归入 Incident。

## 身份

- Work Item ID：`MAINT-<至少三位数字>`。
- 目录：`work/maintenance/<MAINT-ID>-<slug>/`。
- `status.yaml.type`：`maintenance`。
- 主记录：`maintenance.md`。

## 必需结构

```text
<MAINT-ID>-<slug>/
├── maintenance.md
├── analysis.md
├── decisions.md
├── status.yaml
├── issues/
│   └── <ISSUE-ID>.md
├── plans/
│   └── <ISSUE-ID>.md
└── release/
    └── <RELEASE-ID>.md
```

根级四个文件和三个子目录在实例创建时必需；带尖括号的 Issue、Plan、Release 文件只在有真实子产物
时创建。

## 文件职责

| 文件 | 正式内容 |
| --- | --- |
| `maintenance.md` | 触发原因、维护对象、当前/目标状态、范围、验收、执行、验证、影响、回滚和风险 |
| `analysis.md` | 来源证据、兼容性、弃用项、迁移、停机/数据影响、回滚边界和分阶段验证 |
| `decisions.md` | 仅属于该 Maintenance 的目标、窗口、兼容或执行取舍 |
| `status.yaml` | 当前分类、身份、负责人和生命周期状态 |
| `issues/` 与 `plans/` | 可独立验证的维护增量及其同名执行方案 |

当前和目标版本或配置必须引用真实证据；未知兼容性不得默认为兼容。数据或配置变更必须有迁移、兼容和
回滚方案。

## 就绪与完成

进入 `READY` 前，必须明确维护对象、当前与目标状态、驱动因素、兼容性约束、迁移需求、验证方法、
回滚条件和来源证据。只有目标状态、兼容性、迁移与回滚都有验证证据，正式来源已更新，且全部
必需 Issue 满足 [Definition of Done](../../.agents/policies/definition-of-done.md) 时，才可标记 `DONE`。

没有真实请求与证据时，不在本目录创建 Work Item 实例。
