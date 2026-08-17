# Subagent 协调（Subagent Coordination）

## 目的

定义父 Agent 何时可以分派 Subagent、如何隔离写入、验收结果和处理失败。角色（Role）描述职责，
不自动要求启动独立 Agent；分派、计划或状态消息本身不是任务交付物。

## 启动条件

默认不启动 Subagent。只有满足以下任一条件时才允许分派：

1. 用户当前请求明确要求 Subagent、委派、并行或多 Agent；
2. 适用 Workflow 明确要求独立执行者，例如独立 Reviewer，且目标、输入和隔离边界已经确定。

每个任务必须具体、有界，并能独立产出可验证结果。只读任务可以并行；写任务只有在写入目标不重叠或使用
独立 Git Worktree 时才能并行。不得为普通顺序步骤、模糊探索或缩短汇报时间而启动 Subagent。

## 禁止分派

以下情况不得启动或继续 Subagent：

- 目标、Service、Repository、Work Item、Issue、Branch 或允许范围不明确；
- 任务需要尚未取得的产品、架构、破坏性、Merge、Production 或其他人工决定；
- 两个写入者会同时修改同一文件、Branch、Worktree、Provider 对象或外部状态；
- 分派会绕过 Intake、Plan、Policy、Gate、权限、Skill 输入验证或当前用户限制；
- 父 Agent 试图把最终范围决定、Source of Truth 选择、Gate 判定或结果验收外包给 Subagent。

## 任务包

父 Agent 启动 Subagent 前必须提供以下任务包；缺项时不分派：

```yaml
task_id: <当前会话内唯一标识>
role: <Analyst|Architect|Planner|Developer|Debugger|Tester|Reviewer|Documenter>
objective: <一个可验证结果>
inputs:
  - <文件、Commit、Issue、Plan、Evidence 或 Provider 目标>
scope:
  read:
    - <允许读取的路径或对象>
  write:
    - <允许修改的精确路径或 NONE>
  forbidden:
    - <禁止动作或目标>
deliverables:
  - <文件、报告、测试或结构化结论>
validation:
  - <必须执行或检查的最小验证>
dependencies:
  - <前置任务或 NONE>
stop_conditions:
  - <冲突、缺失输入、需要决定或安全边界>
```

输入必须引用当前版本；代码任务至少绑定 Repository、Branch 或 Commit、Issue、Plan 和目标 Worktree。
敏感信息不得进入任务包。父 Agent 不得把预期 Review 结论、隐藏答案或未验证推断当成输入。

## 写入隔离

- Subagent 默认只读；`scope.write` 未明确列出的路径或外部对象一律禁止修改。
- Service 实现只写对应 Issue Worktree；Agent Harness 通用规则维护使用独立外层 Git Worktree。
- 同一精确文件、Branch、Worktree 或 Provider 对象同一时间最多一个写入者；并行数量不设固定值，受此
  单写者规则、任务依赖和当前 Runtime 能力限制。
- Subagent 不得切换、清理、Reset、覆盖或提交另一个会话正在使用的工作区；发现目标变化立即停止并
  返回 `BLOCKED`。
- Commit、Push、PR、外部写动作和清理必须在任务包中明确授权，并继续遵守对应 Skill、Policy 和人工边界。

## 结果包与验收

Subagent 必须返回：

```yaml
status: <PASS|FAIL|BLOCKED|NOT_CONFIGURED|ASK_HUMAN>
summary: <已验证事实>
changed_targets: <实际修改目标或空列表>
evidence: <文件、Diff、命令、测试或 Provider Evidence>
validation: <执行过的检查及结果>
findings: <发现或空列表>
risks: <剩余风险或 NONE>
next_action: <一个有边界的动作或 NONE>
```

父 Agent 必须读取实际文件、Diff、Git/Provider 状态和必要验证证据后才能接受结果。Subagent 的 `PASS`、
计划、状态消息或“已完成”声明不能替代真实产物，也不能自动通过 Workflow、DoR、DoD、Review 或环境 Gate。

## 独立 Review

- Reviewer 必须独立于变更作者，不能审查自己编写或实质修改的内容，也不直接修复审查发现。
- Review 任务绑定最新完整 Diff、当前 Head SHA、Issue、Plan、验证 Evidence 和适用 Policy；输入变化后旧结论
  失效。
- 父 Agent 不向 Reviewer 泄露预期结论；Reviewer 返回可定位 Finding 和
  `APPROVED | CHANGES_REQUESTED | BLOCKED`。
- 没有独立 Reviewer 时 Review Gate 为 `BLOCKED`，不得通过重复自审或启动同一作者的新身份替代。

## 失败、取消与完成

- Subagent 遇到范围冲突、并发写入、输入过期、缺少权限或需要人工决定时立即停止，保留现状并报告已观察
  到的副作用；不得猜测、盲目重试或扩大范围。
- 父 Agent 取消任务时要求在安全边界停止，并检查实际写入、进程、Worktree 和外部动作；不得只记录
  `CANCELLED` 就假设没有副作用。
- 同一根因连续三次主要有效尝试仍未解决时按 [Human Decision](human-decision.md) 返回 `ASK_HUMAN`。
- 只有父 Agent 验证全部必需产物、Evidence、测试和适用 Gate，且没有未收口写入者或阻塞任务时，才能向
  用户声明完成。
