# 模板（Templates）

本目录定义研发产物的可复制 Markdown 结构，不保存真实工作项（Work Item）、问题单（Issue）、方案（Plan）、架构决策记录（ADR）或发布（Release）实例。

## 模板清单

| 类别 | 模板 |
| --- | --- |
| 工作项 | [需求（Requirement）](requirement.md)、[缺陷（Bug）](bug.md)、[事故（Incident）](incident.md)、[技术债（Tech Debt）](tech-debt.md)、[维护（Maintenance）](maintenance.md) |
| 执行产物 | [问题单（Issue）](issue.md)、[方案（Plan）](plan.md)、[发布（Release）](release.md) |
| 决策与复盘 | [决定（Decision）](decision.md)、[架构决策记录（ADR）](adr.md)、[事故复盘（Postmortem）](postmortem.md) |

## 使用规则

1. 五种工作项是全部入口，不新增第六种类型。
2. 问题单、方案和发布必须属于具体工作项，不创建全局 `issues/`、`plans/` 或 `releases/`。
3. 使用 `<...>` 填写已确认内容；未知内容写 `UNKNOWN`，不猜测系统事实。
4. 未执行的动作保留为计划，不能填写为成功；结论必须引用可验证证据。
5. 决定记录工作项内决定；重要跨服务或工作区决策使用 `docs/adr/`，服务内部 ADR 跟随对应服务代码库。

复制模板到正式权威来源（Source of Truth）后再填写；不得在本目录创建产物实例。
