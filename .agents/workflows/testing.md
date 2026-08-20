# 测试工作流（Testing）

## 目的

在不可变版本上执行可追溯测试，统一 Issue、Milestone、Requirement 三级范围与
Local、Daily、Staging、Production 环境的 Evidence 和结果语义。开发者本地验证不等于独立 Formal
Testing。

## 固定顺序

```text
Developer 本地验证与 Self Review
→ 创建本地 Commit，固定 Commit SHA
→ Independent Review 对该 SHA 给出 APPROVED
→ Tester Formal Testing
```

未取得当前 Commit SHA 的独立 Review `APPROVED` 时，不得开始 Formal Testing。实现变化必须由
Developer 重新本地验证、创建新 Commit 并重新 Independent Review；新 SHA 使旧 Review、CI 和测试
Evidence 失效。

## 输入与前置条件

- 父 Requirement、当前 Milestone、Issue、Plan、验收标准、依赖和风险；
- Developer 本地验证与 Self Review Evidence；
- 精确的本地 Commit SHA，以及独立 Reviewer 对同一 SHA 的 `APPROVED` Evidence；
- 测试范围、环境、目标、命令或 Provider、数据约束和预期结果；
- Build Once 后的环境测试还须提供默认分支 Commit、Release 和不可变 Artifact Digest；
- 适用 Provider、权限、endpoint 和上游 Gate 的当前状态。

任一版本绑定、必需输入或前置 Gate 缺失时结果为 `BLOCKED`，不得以历史批准、分支名、`latest` 或工作区
当前内容替代精确版本。

## 测试层级与环境映射

| 层级 | 何时执行 | 最小范围 | 主要环境与版本绑定 |
| --- | --- | --- | --- |
| Issue | 当前 Issue 已有 Review `APPROVED`，无需等待整个 Requirement | 验收标准、回归、单元/组件、适用契约或集成场景 | Local：Review 通过的 Commit SHA；Daily：包含该 Issue 的 Digest |
| Milestone | 必需 Issue 均对各自当前版本 `PASS` | Issue 间集成、契约和 Milestone 验收 | Daily：同一推进链的 Digest；必要时在 Staging 复核 |
| Requirement | 必需 Milestone 均 `PASS` | 跨 Milestone E2E、完整验收和发布风险场景 | Staging：完整 Release Digest；Production：同一 Digest 的发布后验证 |

环境职责固定为：

- **Local**：Developer 先完成本地验证；Review `APPROVED` 后，独立 Tester 可在同一 Commit SHA 上执行
  Issue Formal Testing，不修改工作区。
- **Daily**：验证同一 Digest 的 Issue 批次或 Milestone 集成、契约与场景。
- **Staging**：验证完整 Release Digest 的 Requirement E2E、回归、兼容性及适用迁移/回滚场景。
- **Production**：仅验证同一 Digest 的 Health、Smoke、技术指标、错误率、业务结果和稳定观察窗；准入与
  人工批准仍由 Environment Gate 和 Promotion 决定。

环境必须按 `Local → Daily → Staging → Production` 相邻推进；Build Once 后 Daily、Staging、Production
不得更换 Digest 或重建。详细环境准入遵循
[Environment Gates](../policies/environment-gates.md) 和 [Promotion](promotion.md)。

## Evidence

每次测试至少记录：

- 层级与对象 ID：Issue、Milestone 或 Requirement；
- 环境、时间、执行者及其独立性；
- 版本绑定：Local 使用精确 Commit SHA；Build Once 后同时使用默认分支 Commit、Release 与 Artifact
  Digest；
- 测试项及对应验收标准、命令或 Provider、精确目标、Request/Run ID（如有）、退出状态和必要输出；
- 每个必需测试项的 `PASS | FAIL | BLOCKED`、未覆盖项、失败分类及 Evidence 位置；
- 汇总结论、风险和下一交接对象。

Evidence 只有在对象、环境、Commit/Digest 和测试范围全部匹配当前目标时有效。空结果、未执行、Skip、
未知结果、旧 Commit、旧 Digest、其他环境或无法追溯的输出一律不算 `PASS`。

## 结果与失败回路

- `PASS`：所有必需测试项均已执行，并有当前 Commit/Digest 的成功 Evidence；上级范围只能聚合其全部必需
  子范围的当前 `PASS`。
- `FAIL`：至少一个已执行测试不满足预期；停止受影响范围及后续推进，保留 Evidence 并交回 Developer 或
  Troubleshooting。
- `BLOCKED`：缺少当前 Review `APPROVED`、依赖、版本、Artifact、Provider、权限、环境、测试数据或可信
  Evidence；Provider 未配置时能力可记录 `NOT_CONFIGURED`，Testing 结论仍为 `BLOCKED`。

修复或测试要求导致实现变化时固定返回：

```text
Developer Local Verify → Self Review → New Commit SHA
→ Independent Review APPROVED → Formal Testing Again
```

不得复用旧 SHA/Digest 的 Review、CI 或 Testing Evidence。

## Tester 边界与输出

Tester 必须独立于当前实现执行实例，只负责选择/执行测试、判定结果和记录 Evidence：

- 不修改产品代码、测试代码或协议，不通过弱化断言、扩大超时或跳过测试制造成功；
- 不部署、回滚、合并、Push 或触发未经授权的环境动作；环境动作由 Promotion 及相应 Provider 执行；
- 不批准 Merge、Production 或流程推进，只向编排者报告 `PASS | FAIL | BLOCKED`；
- 产品缺陷交回 Developer，根因未知交给 Troubleshooting，环境/权限问题报告 `BLOCKED`。

输出为三级测试结果、Commit/Digest Evidence、失败与未覆盖项、剩余风险和有边界的下一交接，不输出无证据
批准。
