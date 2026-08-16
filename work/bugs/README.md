# 缺陷（Bug）

本目录只保存“已有行为偏离明确预期”且不需要立即线上止血的普通缺陷。分类、ID、状态和子产物通用
规则以 [`work/README.md`](../README.md) 为准，正文格式使用
[Bug 模板](../../.agents/templates/bug.md)。存在当前生产中断、降级或紧急恢复目标时必须归入 Incident。

## 身份

- Work Item ID：`BUG-<至少三位数字>`。
- 目录：`work/bugs/<BUG-ID>-<slug>/`。
- `status.yaml.type`：`bug`。
- 主记录：`bug.md`。

## 必需结构

```text
<BUG-ID>-<slug>/
├── bug.md
├── investigation.md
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
| `bug.md` | 预期/实际行为、影响、严重程度、复现条件、证据、修复验收标准和临时方案 |
| `investigation.md` | 原始证据、复现结果、假设与实验、排除项、已确认根因和回归测试要求 |
| `decisions.md` | 仅属于该 Bug 的行为、范围或修复取舍决定 |
| `status.yaml` | 当前分类、身份、负责人和生命周期状态 |
| `issues/` 与 `plans/` | 针对已确认根因的独立修复边界及一一对应的执行方案 |

调查必须区分事实和假设。不能复现时记录已验证条件和证据缺口，不得猜根因；修复不得通过删除或跳过
测试、弱化断言、吞异常或不合理 Timeout 制造成功。

## 就绪与完成

进入 `READY` 前，必须记录预期行为、实际行为、影响、严重程度、复现证据或不可复现证据，以及回归
验证方式。代码修改前还必须有已确认根因、成对的 Issue/Plan 和 Development Ready `PASS`。
只有根因有证据、回归测试能在修复前暴露同一根因并在修复后通过，且全部必需 Issue 满足
[Definition of Done](../../.agents/policies/definition-of-done.md) 时，才可标记 `DONE`。

没有真实请求与证据时，不在本目录创建 Work Item 实例。
