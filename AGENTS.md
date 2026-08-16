# Agent Engineering Workspace 指令

## 架构基线

开始任何任务前，先阅读：

```text
docs/architecture/agent-engineering-workspace.md
```

## 核心目录

- `.agents/`：Agent 工作协议。
- `docs/`：系统和工程知识。
- `work/`：Work Item 上下文。
- `repos/`：真实服务独立 Git Repo 的基准视图。
- `worktrees/`：Issue 级实际开发区。

## Source of Truth

发生冲突时按以下顺序处理：

```text
用户当前会话最新确认
→ .codex-handoff/03-FINAL-DECISIONS.md
→ .codex-handoff/04-EXPLICITLY-EXCLUDED.md
→ .codex-handoff/05-FINAL-DIRECTORY-STRUCTURE.md
→ AGENTS.md
→ docs/architecture/agent-engineering-workspace.md
→ 当前 Phase 文档
→ 其他交接文档
→ .codex-handoff/repository-seed/
→ Agent 推断
```

## 当前阶段

当前为：

```text
Phase 1 — Framework Skeleton
```

只允许维护：

- 最终目录骨架；
- 最小 README；
- 根 AGENTS.md；
- 总体架构骨架文档。

不得提前：

- 实现真实 Workflow / Policy / Role / Template / Skill；
- 写 Script；
- 接入 CI/CD；
- Clone 服务；
- 创建 Work Item；
- 创建 ADR；
- 创建 Worktree；
- 执行业务开发。

## 禁止目录

不得创建：

```text
contracts/
scripts/
config/
releases/
system/
adr/
.agents/contracts/
```
