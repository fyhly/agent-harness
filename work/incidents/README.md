# 事故（Incident）

本目录只保存线上中断、降级或需要优先恢复稳定性的事故。分类、ID、状态和子产物通用规则以
[`work/README.md`](../README.md) 为准，正文格式使用
[Incident 模板](../../.agents/templates/incident.md)。处理顺序固定为先止血和恢复，再完成根因分析、
永久修复与复盘，不得改走普通 Requirement 流程。

## 身份

- Work Item ID：`INC-<至少三位数字>`。
- 目录：`work/incidents/<INC-ID>-<slug>/`。
- `status.yaml.type`：`incident`。
- 主记录：`incident.md`。

## 必需结构

```text
<INC-ID>-<slug>/
├── incident.md
├── investigation.md
├── mitigation.md
├── decisions.md
├── status.yaml
├── issues/
│   └── <ISSUE-ID>.md
├── plans/
│   └── <ISSUE-ID>.md
├── release/
│   └── <RELEASE-ID>.md
└── postmortem.md
```

五个根级 Markdown 文件、`status.yaml` 和三个子目录在实例创建时必需；活跃响应期间尚未完成的调查、
永久修复和复盘应明确写 `PENDING` 或 `UNKNOWN`，不得虚构结论。带尖括号的子文件只在有真实产物时
创建。

## 文件职责

| 文件 | 正式内容 |
| --- | --- |
| `incident.md` | 当前影响、严重程度、稳定状态、时间线、事实/假设、恢复标准和行动引用 |
| `mitigation.md` | 已考虑和已执行的止血、回滚、隔离或恢复动作，以及负责人、风险和验证结果 |
| `investigation.md` | 服务稳定后的事件链、实验、排除项、触发因素、根因、促成因素和检测缺口 |
| `decisions.md` | 该 Incident 内的处置、范围和永久修复决定；Production 风险动作保留人工批准证据 |
| `postmortem.md` | 该 Incident 完整复盘正文；`docs/postmortems/` 只提炼长期知识，不复制正文 |

服务未稳定时，安全、可逆、可验证的止血优先于完整根因；Production 动作仍必须遵守
[人工决策策略](../../.agents/policies/human-decision.md)。不存在 Emergency Release 快捷通道。

## 就绪与完成

响应开始至少要记录当前影响、严重程度、时间线起点、服务稳定状态和下一项止血动作；缺少完整根因不
阻止安全响应。服务恢复不等于 Work Item 完成。只有稳定性有证据、永久修复或明确跟踪 Issue 已建立，
时间线、根因、行动项与 `postmortem.md` 完成，并满足
[Definition of Done](../../.agents/policies/definition-of-done.md) 时，才可标记 `DONE`。

没有真实事故与证据时，不在本目录创建 Work Item 实例。
