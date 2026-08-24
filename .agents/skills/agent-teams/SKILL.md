---
name: agent-teams
version: 1.0.0
description: 将通用协作契约映射到运行时可选的 Agent Teams 能力
owner: agent-engineering-workspace
provider: runtime-discovered
provider_required: false
side_effects: 可创建、更新和删除运行时 Team、Member、Task 与 Mailbox 消息；不安装插件，不修改长期事实
---

# Agent Teams

## 定位

本 Skill 是 [Collaboration Policy](../../policies/collaboration.md) 的可选运行时适配器，不是任何 Workflow
或 Gate 的硬依赖。它不安装、启用或配置插件，不假设 Provider 名称、工具名称、外部 CLI 或具体参数；调用方
只能使用当前运行时实际暴露且可验证的能力。

运行态 Team、Task、Mailbox 和状态只用于调度，不是长期 Source of Truth。范围、分派、设计、变更和
Review/Test/CI/Provider 结果仍须写入 Collaboration Policy 指定的正式文档、Git 与 Evidence。

## 动作与映射

```text
detect
create-team
add-member
create-task
send-mailbox
inspect-status
submit-handoff
reassign-task
delete-team
```

| 通用协作语义 | Agent Teams 映射 |
| --- | --- |
| Coordinator | Team Captain |
| 执行实例与 Role | Member；Role 是职责，Member/Provider 只是承载者 |
| Task Packet | Task 正文与元数据 |
| `depends_on` | Task dependencies；依赖未结算时 Task 不得开始 |
| 协调通知 | Mailbox message，必须带 Issue、Role、`attempt` 和适用的目标 SHA |
| 分派版本 | 单调递增的 Task `attempt` |
| 当前运行进度 | Task/Member status；仅供协调，必须重新核验 |
| 换人 | 旧执行停止或隔离后 reassign，并递增 `attempt` |
| 结果与结算 | `submit-handoff` 消费 Handoff；核验并回写后将当前 Task 合法转换为已结算 |
| 生命周期结束 | `inspect-status` 证实全部必需 Task 合法结算后 delete Team |

Team Captain 不因该映射获得 Developer、Reviewer 或 Tester 权限，也不得代替独立执行实例。

## 输入契约

```yaml
inputs:
  action:
    type: enum(detect, create-team, add-member, create-task, send-mailbox, inspect-status, submit-handoff, reassign-task, delete-team)
    required: true
    source: 调用方
    validation: 必须是九个已定义动作之一
    sensitive: false
  work_item:
    type: id-and-reference
    required: true
    source: 正式 Work Item
    validation: 必须唯一解析到当前 Work Item 正式来源
    sensitive: false
  issue:
    type: id-and-reference
    required: false
    source: 正式 Issue
    validation: 除 detect/create-team/delete-team 外必需，且必须归属 work_item
    sensitive: false
  task_packet:
    type: object
    required: false
    source: Coordinator
    validation: create-task/reassign-task 必需；必须满足 Collaboration Policy 的全部 Task Packet 字段
    sensitive: false
  team_ref:
    type: runtime-reference
    required: false
    source: create-team 结果或当前已核验运行态
    validation: 除 detect/create-team 外必需，且必须唯一指向本 Work Item 的活跃 Team
    sensitive: false
  member_ref:
    type: runtime-reference
    required: false
    source: add-member 结果或当前已核验运行态
    validation: add-member 以外涉及执行者的动作必需，且 Role、执行实例和独立性必须匹配 Task Packet
    sensitive: false
  task_ref:
    type: runtime-reference
    required: false
    source: create-task 结果或当前已核验运行态
    validation: send-mailbox/inspect-status/submit-handoff/reassign-task 必需，且必须匹配 Issue、Role 和当前 attempt
    sensitive: false
  message:
    type: object
    required: false
    source: Coordinator 或执行者
    validation: send-mailbox 必需；仅含协调信息，并带 Issue、Role、attempt 和适用的 target_sha
    sensitive: false
  handoff:
    type: object
    required: false
    source: 当前执行者
    validation: submit-handoff 必需；必须满足 Collaboration Policy 的 Handoff 字段并绑定当前 task_ref 与 attempt
    sensitive: false
```

缺少、冲突、过期或不能唯一解析的输入返回 `BLOCKED`，不得从 Mailbox 或旧运行态猜测正式状态。敏感信息
不得放入 Task、Mailbox、Evidence 或返回值。

## 能力探测与降级

每次有副作用的动作前都先执行等价的 `detect`，通过当前运行时的能力发现机制验证以下能力是否真实暴露且
当前可调用：Team 创建/删除、Member 管理、带 dependencies 与 `attempt` 的 Task 管理、Mailbox、状态读取、
reassign，以及消费 Handoff 并以可回读方式把当前 Task 转换为已结算状态。映射到具体插件的动作只有在运行时
明确暴露对应能力及调用契约时才可执行；不得枚举猜测 Provider、工具、命令或方法名。

- 能力完整时，`detect` 才返回 `PASS`；`CONFIGURED` 不代表后续动作成功。
- 能力未暴露或未配置时返回 `NOT_CONFIGURED`，`changed_targets: []`，且不得尝试安装或启用插件。
- 能力存在但权限、契约、目标或状态无法验证时返回 `BLOCKED`；调用失败后保留真实 Evidence，不伪造成功。
- Agent Teams 是可选增强。`NOT_CONFIGURED` 后，调用方可另行选择普通 Subagent Provider；仍不可用时分派给
  满足 Role/独立性要求的人工执行者。两者都不存在时任务为 `BLOCKED`，Coordinator 不得静默代做。
- 降级路径必须生成同样的 Task Packet、`attempt`、Handoff 和正式 Evidence；Agent Teams 的
  `NOT_CONFIGURED` 不得改写为 `PASS`。

## 调度规则

1. `create-team` 只为精确 Work Item 创建一个 Team，并把 Coordinator 映射为 Team Captain；已有匹配 Team
   时复用已核验引用，不重复创建。
2. `add-member` 记录实际执行实例和 Role。一个 Issue 同时只能有一个 Developer Owner；Developer、Reviewer
   和 Tester 必须是相互独立的执行实例。
3. `create-task` 原样绑定 Task Packet 的 Issue、Role、executor、provider、`depends_on` 版本、Base SHA、
   Branch、Worktree、允许范围、`attempt` 和完成条件。依赖未满足或目标重叠时返回 `BLOCKED`。
4. Member 已有活跃 Task 时不得重复分派同一工作；Coordinator 也不得并行接管。只有当前 `attempt` 的结果
   可以更新当前调度状态，迟到、取消或旧 attempt 结果只保留为历史 Evidence。
5. `send-mailbox` 只发送协调或 Handoff 通知。送达不代表 Handoff 被接受，也不能替代文件、Git、测试或
   Provider Evidence。
6. `inspect-status` 读取最小必要字段，并与 Task Packet、当前 `attempt` 和正式来源核对；不得复制或序列化
   整个运行态对象。

## 安全 Reassign

`reassign-task` 必须按以下顺序执行：

1. 读取并核验当前 Task、Member、`attempt` 和允许范围。
2. 请求旧执行者停止，取消旧 Task，并使旧 `attempt` 失效；不得仅发送 Mailbox 后直接换人。
3. 确认旧执行已经停止后，才允许新执行者复用同一 Worktree。无法确认时返回 `BLOCKED`；若必须继续，只能
   使用写入不重叠的隔离目标或独立 Worktree，并在新 Task Packet 明确边界。
4. 将 `attempt` 单调递增，核验新执行者的 Role、权限和独立性，再 reassign 并发送完整新 Task Packet。
5. 拒绝旧 `attempt` 的后续状态、提交和 Handoff 覆盖当前分派；保留它们作为历史 Evidence。

换人不授权 Team Captain/Coordinator 实施写入。

## Handoff、结算与清理

执行者完成、受阻或退出时返回 Collaboration Policy 定义的 Handoff。`submit-handoff` 是消费该 Handoff 并
结算 Task 的明确写动作，必须按以下顺序执行：

1. 读回 Task 与 Task Packet，确认 Task 尚未结算、未取消，Handoff 的 Issue、Role、Base SHA、`attempt` 均
   匹配当前分派；旧 attempt、迟到结果或已失效分派返回 `BLOCKED`，只能保存为历史 Evidence。
2. 核验 `target_sha` 或等价目标版本与当前实际 Git/正式版本一致，并满足 `done_when`；只有任务契约明确允许
   无结果版本的 outcome 才可使用 `NONE`。核验 Handoff outcome 合法、Evidence 非空且可追溯到本次执行，
   必需 Provider 状态、测试、Review 或其他 Gate Evidence 不得缺失、过期或绑定其他 SHA。
3. 把范围和状态写回 Work Item/Issue，把决定写回 Decision/ADR，把变更写入 Git，并把测试、Review、CI 和
   Provider 结果写入对应 Evidence；Mailbox 只保留通知引用。正式回写及其版本无法核验时不得结算。
4. 仅允许把当前 attempt 的未结算 Task 转换为与已接受 Handoff outcome 对应的终态“已结算”；取消、旧
   attempt、终态间改写或不受运行时契约支持的转换均非法。写后必须读回并核对 Task、attempt、outcome、
   target SHA/版本和 Evidence 引用完全一致，才返回 `PASS`；未知或部分成功返回 `BLOCKED`/`FAIL`，不得盲重试。

`delete-team` 前必须重新执行 `inspect-status`：以正式 Issue/Plan 与 Task Packet 确定全部必需 Task，逐一证实
其当前 attempt 已通过上述合法转换结算、Handoff 与 target SHA/版本及 Evidence 仍有效，且没有活跃 Member
写入或未结算/取消替代的必需 Task。只有该完整检查 `PASS` 后才可删除 Team；缺项、旧 attempt、状态未知或
检查期间变化均返回 `BLOCKED`。删除只清理运行态协调对象，不删除正式文档、Git、Evidence 或审计记录；删除
失败返回 `FAIL` 或 `BLOCKED` 并保留引用供恢复，不回滚已接受的正式结果。

## 输出与 Evidence

每次调用返回符合 [Skill Contract](../skill-contract.md) 的结构：

```yaml
status: PASS | FAIL | BLOCKED | NOT_CONFIGURED
summary: 只描述已验证的本次结果
changed_targets: [实际创建、更新或删除的运行态引用]
evidence:
  - type: 外部能力结果 | 文件 | 命令输出 | 测试 | 日志
    source: 运行时能力或正式路径
    timestamp: ISO-8601-with-timezone
    reference: 脱敏的稳定引用、路径或摘要
    summary: 该证据证明的事实
error:
  location: 失败动作或 none
  cause: 可验证原因或 none
  fix: 有边界的恢复动作或 none
next_action: 不绕过 Policy、Gate 或人工决定的下一动作或 none
```

Evidence 至少记录能力探测结果、Team/Task 的脱敏引用、Issue、Role、当前 `attempt`、适用 SHA、动作前后状态
和正式回写路径。不得记录 Token、秘密、完整运行态对象或未经核验的完成声明。

## 安全契约

- 允许读取当前 Work Item 的正式协作信息和本 Skill 创建的运行态对象；只允许修改这些运行态对象。
- 不安装/启用插件，不修改 Workflow、Policy、Role、Template、代码或正式文档；正式回写由对应 Role 在其
  已授权范围内执行，本 Skill 只要求并核验回写。
- 创建、分派、消息、`submit-handoff`、reassign 和删除前必须解析精确 Team/Task/Member 与当前 `attempt`。
  相同 Task 的写动作必须串行；不同 Task 仅在依赖满足且写入范围不重叠时并行。
- 重试前先读回状态。创建和删除仅在运行时明确支持且前后状态可核验时视为幂等；结果未知时不得盲目重试。
- 删除 Team 和取消旧执行必须满足本 Skill 的明确前置条件；不得扩大到其他 Team、Work Item 或正式 Evidence。
- 本 Skill 不授权 Push、Merge、发布、Production 或任何其他 Gate；相关动作仍遵守各自 Policy 与人工决定。
