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
Phase 6 — Environment Promotion
```

只允许维护：

- Build Once、不可变 Artifact 摘要与 `Local → Daily → Staging → Production` 逐级门禁协议；
- Promotion、Release、Environment Gate、Provider Status、Release Template 与 `docs/system/environments.yaml`
  的 Production 人工批准、发布后验证、回滚和当前 Provider 事实接线；
- 测试和 Runbook 入口的当前阶段边界；
- `.agents`、Workflow、`README.md`、`AGENTS.md`、架构、Work Item 与知识入口的阶段一致性同步。

不得：

- 仅凭本机存在 CLI 或部分认证子能力，就声称 Artifact、Build、Deployment、Environment Testing、
  Observability 或 Database Read-only Provider 已配置；
- 在缺少真实服务、应用/流水线/环境端点、Artifact Digest、日志/指标/链路追踪的可观测范围或
  数据库只读目标时创建虚假适配器、执行环境推进或把 Gate 标记为 `PASS`；
- 为不同环境重新构建、跳过 Daily/Staging、复用历史 Production Approval，或把部署成功等同于
  发布成功；
- 执行 Production 部署，或未经人工明确决定执行 Merge、Force Push、回滚等高影响动作；
- 弱化 Phase 5 的 GitHub `NOT_CONFIGURED` / 交付 `BLOCKED` 事实，或把本地协议就绪写成真实
  发布成功。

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
