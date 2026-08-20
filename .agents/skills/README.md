# 技能（Skills）

Skill 定义一个具体动作如何执行。所有 Skill 均遵循 [Skill Contract](skill-contract.md)。

## 当前技能

| Skill | 能力 | Provider |
| --- | --- | --- |
| [Repository Onboarding](repository-onboarding/SKILL.md) | 按 `services.yaml` 同步并检查 Service Repository 基准 | 本地 `git-cli` 与 Repository 访问能力，必需 |
| [Issue Worktree](issue-worktree/SKILL.md) | 创建、检查和安全清理 Issue 级 Git Worktree | 本地 `git-cli`，必需 |
| [Git Delivery](git-delivery/SKILL.md) | 在精确 Issue Worktree 中 Commit、检查并安全 Push | 本地 `git-cli`，必需 |
| [GitHub Delivery](github-delivery/SKILL.md) | 创建或检查 Draft PR，并验证 required CI、Review 与 `READY_TO_MERGE` | `github-cli`，必需；当前 `NOT_CONFIGURED` |
| [Agent Teams](agent-teams/SKILL.md) | 将通用协作契约映射到可选的运行时 Team、Member 与 Task | 运行时能力探测，可选；未配置时降级到普通 Subagent 或人工路径 |

每个具体 Skill 使用独立目录：

```text
.agents/skills/<skill-name>/
├── SKILL.md
├── scripts/      # 可选
├── templates/    # 可选
└── examples/     # 可选
```

## 约束

1. 每个 Skill 必须遵守 Skill Contract，明确 Metadata、Input、Output、Status、Evidence 和 Safety。
2. Script 只能位于所属具体 Skill 的 `scripts/` 内；禁止顶层 `scripts/`、`.agents/scripts/` 和共享脚本目录。
3. Skill 只有在动作完成且有可验证证据时才能返回 `PASS`。
4. 必需 Provider、工具、认证或端点未配置时，Skill 返回 `NOT_CONFIGURED`，调用 Workflow 或 Gate 必须保持 `BLOCKED`。
5. 禁止用模拟结果、跳过步骤或无证据描述替代真实 Provider 成功。
