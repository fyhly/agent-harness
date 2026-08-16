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
Phase 5 — Git Delivery
```

只允许维护：

- `.agents/skills/README.md`、`.agents/skills/git-delivery/` 的 Commit、检查和安全 Push 能力；
- `.agents/skills/github-delivery/` 的 GitHub preflight、Draft PR、required CI、Review 与
  `READY_TO_MERGE` 门禁；
- Review、Delivery Safety、Definition of Done、Provider Status 与 Issue 交付证据接线；
- `.agents` 与 Workflow 总入口，以及 Intake、Promotion、Release、Environment Gate 的当前阶段边界；
- `README.md`、`AGENTS.md` 与架构文档的阶段一致性同步。

不得提前：

- 在 `gh`、认证、Repository、Head、Base 或 SHA 未验证时创建 PR 或声称 GitHub 已配置；
- 将本地 bare Remote Push 当作 GitHub、PR、CI 或 Review 成功证据；
- Force Push、覆盖远程历史、自动合并、未授权 Merge 或删除 Branch；
- 将 pending、unknown、空结果、非 required 检查或旧 SHA 的结果标记为 CI `PASS`；
- 以实现者自审、旧 SHA 批准或未解决的 `CHANGES_REQUESTED` 代替当前变更的独立 Review；
- 接入 Artifact、环境、部署、Observability 或 Production Provider；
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
