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

## 事实来源优先级（Source of Truth）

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
Phase 4 — Multi-Repo 与本地开发闭环
```

只允许维护：

- `.gitignore`、`repos/` 与 `worktrees/` 的基准和 Issue 级隔离规则；
- `.agents/skills/README.md` 与 `.agents/skills/issue-worktree/` 的创建、检查和安全清理能力；
- Development、Delivery Safety 与本地 `LOCAL_READY` 证据接线；
- `README.md`、`AGENTS.md` 与架构文档的阶段一致性同步。

不得提前：

- 在没有用户提供真实来源时 Clone Repo，或根据 Repo 名称猜测系统事实；
- 创建业务 Work Item，或把一次性（disposable）验收 Repo 写入 `docs/system/`；
- 直接在 `repos/` 基准视图开发，或将嵌套 Repo 作为 Submodule/Gitlink 提交；
- 对有未提交变更（dirty）、越界或关联不一致的 Worktree 强制清理，或删除 Branch；
- 接入 PR / MR、CI/CD 或部署 Provider；
- 把未知事实或未配置能力标记为 PASS。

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
