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
Phase 3 — 系统知识与 Work Item 模型
```

只允许维护：

- `docs/system/` 的事实结构与维护规则；
- `work/` 的五类 Work Item 模型；
- `README.md`、`AGENTS.md` 与架构文档的阶段一致性同步。

不得提前：

- 根据 Repo 名称猜测服务职责、依赖或领域；
- 创建虚构服务、依赖、领域或示例 Work Item；
- Clone 或修改真实服务 Repo；
- 创建真实 Worktree；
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
