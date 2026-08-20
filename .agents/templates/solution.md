# Solution：<Requirement 标题>

## 元数据

- Requirement：`<requirement.md 相对链接>`
- 状态：`<DRAFT|READY|CONFIRMED|SUPERSEDED>`
- Architect：`<执行者或 UNKNOWN>`
- Revision：`<修订标识或 UNKNOWN>`
- Content Digest：`<摘要或 UNKNOWN>`
- 更新日期：`<YYYY-MM-DD>`

## 目标与设计依据

- 目标：`<如何满足 Requirement 的期望结果>`
- Requirement Evidence：`<引用或 UNKNOWN>`
- 约束：`<已确认约束或 UNKNOWN>`

## 总体设计

<描述边界、关键流程、数据或交互，以及选择该设计的原因。>

## 角色与职责

- Requirement Owner：`<执行者或 UNKNOWN>`
- Architect：`<执行者或 UNKNOWN>`
- Coordinator：`<执行者或 UNKNOWN>`
- Developer / Reviewer / Tester 分配规则：`<规则或 UNKNOWN>`

## Milestone 与依赖图

| Milestone | depends_on | execution | Owner | 状态 |
| --- | --- | --- | --- | --- |
| `<MS-YYYYMMDD-slug 相对链接>` | `<Milestone ID、NONE 或 UNKNOWN>` | `<SEQUENTIAL|PARALLEL_ALLOWED>` | `<执行者或 UNKNOWN>` | `<状态>` |

## 验收映射

| Requirement 验收标准 | Milestone | 验证方式 | 预期 Evidence |
| --- | --- | --- | --- |
| `<标准>` | `<Milestone ID>` | `<方法>` | `<引用类型>` |

## 风险与决策

- 风险：`<风险或 UNKNOWN>` — 缓解：`<措施或 UNKNOWN>`
- Decision / ADR：`<相对链接或 NONE>`

## 人工确认

- 状态：`<PENDING|CONFIRMED|REJECTED>`
- 确认人：`<人员或 UNKNOWN>`
- 确认时间：`<时间戳或 UNKNOWN>`
- 绑定 Requirement Revision / Digest：`<标识和摘要或 UNKNOWN>`
- 绑定 Solution Revision / Digest：`<标识和摘要或 UNKNOWN>`
- Evidence：`<可验证引用或 PENDING>`

没有实际人工确认时保持 `PENDING`；Requirement 或 Solution 的绑定内容实质变化后，原确认失效并需重新确认。
