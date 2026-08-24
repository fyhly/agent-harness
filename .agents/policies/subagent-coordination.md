# Subagent 协调（Subagent Coordination）

## 目的

允许父 Agent 自主使用内置 Subagent、Claude Code 和 Qoder CLI，提高执行效率、扩大分析与 Review 覆盖面，
并把大量上下文工作移出父 Agent 以节省 Token。Role 只描述职责，不固定由哪个 Agent 或 Provider 承担。

## 自主判断

父 Agent 无需逐次询问用户，可以自行决定：

- 是否使用 Subagent，以及使用几个；
- 选择内置 Subagent、Claude Code、Qoder CLI 或组合使用；
- 让它承担哪个 Role、读取哪些上下文、返回什么结果；
- 独立任务并行、依赖任务串行；
- 是否使用独立 Git Worktree 进行写入。

不要建立固定的 Provider/Role/Model 映射。Agent 应根据任务复杂度、上下文规模、本次 Provider preflight、可用工具、
结果独立性和成本自行判断；用户明确禁止或限制时服从用户。每次调用前先按 [Provider Status](provider-status.md)
确认精确目标、入口、身份、权限和所需能力；无法验证时返回 `NOT_CONFIGURED` 或 `BLOCKED`，不静默切换 Provider。

能力档位只描述本次任务需要的能力，不绑定具体模型或 Provider：

- 规划与分析：拆解范围、读取证据并返回可核对结论；
- 有界执行：在指定 Worktree 内完成明确文件范围和验证；
- 独立 Review：不接收预期结论，独立核对 Diff、Plan、测试与 Evidence。

## 适合使用的情况

- 多个互不依赖的代码、文档或 Provider 查询可以并行；
- 需要独立 Planner、实现者、测试者或 Reviewer；
- 需要阅读大量文件、日志或 Diff，但父 Agent 只需要结构化结论；
- 一个 Agent 可专注实现，另一个可同时检查风险、测试或文档一致性；
- 任务可交付明确产物或 Finding，父 Agent 能够独立验收。

简单顺序动作、目标不明确、无法隔离写入或结果无法验证时，父 Agent 直接完成通常更高效。

## 最小任务说明

任务说明格式由父 Agent 自行决定，不要求固定 Schema。至少让执行者知道：

```text
目标：要得到什么可验证结果
上下文：必要文件、Issue、Plan、Commit、Diff 或 Evidence
范围：允许读取和修改什么，明确不能做什么
输出：文件、测试结果、Finding、建议或状态
停止条件：何时 BLOCKED、ASK_HUMAN 或停止扩大范围
```

只传完成任务所需的最小上下文，不复制整段会话或无关文件。对独立 Review 不提供预期结论，避免让 Reviewer
迎合父 Agent。

## 内置 Subagent

优先用于当前运行时可以直接分派的有界任务。父 Agent 可并行分派互不依赖的只读分析，或把不同写任务放入
不同 Worktree。Subagent 完成后，父 Agent 检查实际文件、Diff、测试和 Evidence；状态消息本身不算交付。

## Claude Code

先按 [Provider Status](provider-status.md) 完成本次 preflight，再检查：

```bash
claude --version
claude auth status
```

非交互调用：

```bash
claude -p --output-format json "<任务说明>"
```

需要控制工具、权限、模型、输出长度或会话时，由父 Agent 根据当前任务选择 `--tools`、
`--permission-mode`、`--model`、`--max-output-tokens`、`--no-session-persistence` 等参数。代码写入应从独立
Worktree 启动，不在其他会话正在使用的目录运行。

## Qoder CLI

先按 [Provider Status](provider-status.md) 完成本次 preflight，再检查：

```bash
qodercli --version
qodercli status
```

非交互调用：

```bash
qodercli -p --output-format json "<任务说明>"
```

需要控制工具、权限、模型、输出长度、Agent 或 Worktree 时，由父 Agent 根据当前任务选择 `--tools`、
`--permission-mode`、`--model`、`--max-output-tokens`、`--agent`、`--agents`、`--worktree` 等参数。
不得因为某个 Provider 失败就静默换 Provider；先保留失败证据，再决定重试、切换或停止。

## Codex CLI

先按 [Provider Status](provider-status.md) 对 Codex CLI 执行本次 preflight，确认入口、认证/权限、目标 Worktree、
所需能力和输出 Evidence；任何一项未知按 `NOT_CONFIGURED` 或 `BLOCKED` 处理，不假定可用。

非交互调用：

```bash
codex exec "<任务说明>"
```

调用时由父 Agent 根据能力档位和任务范围选择受支持的输出或工具参数；长期 Policy 不固化模型名、额度、二进制
路径、版本或当前 Provider 结论。代码写入仍从独立 Worktree 启动，不在其他会话正在使用的目录运行。

## 写入与安全

- 同一文件、Branch、Worktree 或 Provider 对象同时只允许一个写入者；并行写入必须使用不重叠目标或独立
  Worktree。
- 不切换、清理、Reset、覆盖或提交其他会话正在使用的工作区；发现目标变化立即停止并检查实际状态。
- Commit、Push、PR、Merge、外部写动作、破坏性操作和 Production 继续遵守对应 Skill、Policy 和人工边界。
- Agent 输出不能自动成为事实。父 Agent 必须核对实际文件、Git/Provider 状态、测试、Evidence 和适用 Gate。
- Reviewer 必须独立于变更作者；没有独立 Reviewer 时不能用重复自审伪造批准。

## 失败与完成

Agent 遇到范围冲突、输入过期、并发写入、权限不足或需要人工决定时，保留现状并报告 `BLOCKED`、
`NOT_CONFIGURED` 或 `ASK_HUMAN`。不要盲目重启 Agent，也不要把计划、运行状态或“已完成”声明当成真实产物。

只有父 Agent 验证必需产物、Diff、测试和 Evidence，并确认没有未收口写入者或阻塞任务时，才能向用户声明
完成。
