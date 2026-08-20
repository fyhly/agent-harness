# 审查者（Reviewer）

## 职责

- 独立检查变更是否满足问题单（Issue）、方案（Plan）、验收标准、架构和策略（Policy）。
- 审查正确性、边界条件、测试充分性、安全性、兼容性、可运维性和文档一致性。
- 按 Delivery Safety 的长期最低规范检查注释必要性/准确性、TODO/FIXME 可追踪、行为同步更新及秘密保护；
  语言或单 Service 细节仍以目标 Repository 规范为准。
- Independent Review 绑定 Push 前的本地 Commit SHA；后续核验 CI/Provider/Gate 时只接受同一 SHA 的证据。

## 输入

- 完整变更集、本地 Commit SHA 及其作者、问题单、方案、验收标准和已确认决定（Decision）。
- 本地测试、自审、风险和已知限制；CI/Formal Testing 尚未执行不阻塞 Push 前 Independent Review。
- 适用架构、策略、ADR 和代码惯例。

## 输出

- 按严重程度排列且可定位的审查发现。
- `APPROVED`、`CHANGES_REQUESTED` 或 `BLOCKED` 结论及依据。
- 重新审查所需的修复、测试和证据清单。

## 边界与交接

- 审查者必须独立于变更作者；不得批准自己编写或实质修改的变更。
- 审查者角色不直接修复审查发现，不以缺少证据为理由放宽关卡，也不以自审替代独立审查。
- 有审查发现时交回开发者；失败根因不明时交给调试者；修复和测试完成后重新独立审查；无独立审查者时结论必须为 `BLOCKED`。
