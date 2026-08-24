# 技术债（Tech Debt）

本目录只保存以保持约定外部行为为前提、旨在减少结构性复杂度、长期维护成本或工程风险的 Work Item。
分类、ID、状态和子产物通用规则以 [`work/README.md`](../README.md) 为准，正文格式使用
[Tech Debt 模板](../../.agents/templates/tech-debt.md)。目标若改变用户或业务行为，必须归入 Requirement。

## 身份

- Work Item ID：`DEBT-<至少三位数字>`。
- 目录：`work/tech-debt/<DEBT-ID>-<slug>/`。
- `status.yaml.type`：`tech-debt`。
- 主记录：`tech-debt.md`。

## 必需结构

```text
<DEBT-ID>-<slug>/
├── tech-debt.md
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
| `tech-debt.md` | 技术债说明、证据、保留成本、目标状态、行为约束、范围、验收标准和风险 |
| `analysis.md` | 可验证基线、必须保持的行为、选项比较、目标指标、增量边界和测量方法 |
| `decisions.md` | 仅属于该 Tech Debt 的取舍；长期架构改变链接 `docs/adr/` |
| `status.yaml` | 当前分类、身份、负责人和生命周期状态 |
| `issues/` 与 `plans/` | 可独立回滚和审阅的增量，以及同名执行方案 |

不能仅以代码整洁偏好作为债务证据，也不能顺带引入未需要的框架、抽象或外部行为变化。未知基线或指标
写 `UNKNOWN`，不能当作改善已证实。

## 就绪与完成

进入 `READY` 前，必须有债务证据、当前成本或风险、可衡量改善目标、必须保持的外部行为、基线证据和
明确边界。只有改善指标有验证证据、约定行为未回归、无遗留无主迁移步骤，且全部必需 Issue 满足
[Definition of Done](../../.agents/policies/definition-of-done.md) 时，才可标记 `DONE`。

没有真实请求与证据时，不在本目录创建 Work Item 实例。
