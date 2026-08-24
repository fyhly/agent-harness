# 技能契约（Skill Contract）

未来每个具体 Skill 的 `SKILL.md` 都必须满足本合同。本文件是协议，不是可执行 Skill。

## 1. 元数据（Metadata）

每个 Skill 必须声明：

```yaml
name: <稳定技能名称>
version: <契约兼容版本>
description: <单一具体动作>
owner: <维护者>
provider: <外部能力名称或-none>
provider_required: <true-or-false>
side_effects: <none-或副作用摘要>
```

- `name` 在 Workspace 内唯一且稳定。
- `description` 只描述一个边界明确的能力，不包含未实现能力。
- `provider` 是外部服务、CLI 或运行时依赖；纯本地能力填写 `none`。
- `side_effects` 必须说明是否读取、创建、修改、发布或删除外部或本地状态。

## 2. 输入契约（Input Contract）

`SKILL.md` 必须列出每个输入的名称、类型、是否必需、来源、验证规则和敏感性。

```yaml
inputs:
  <输入名称>:
    type: <类型>
    required: <true-or-false>
    source: <调用方-用户-工作项或环境>
    validation: <校验规则>
    sensitive: <true-or-false>
```

规则：

1. 执行前验证必需输入；缺少或无效输入返回 `BLOCKED`，不得猜测。
2. 路径、Repository、Work Item、环境和外部资源标识必须解析到明确目标。
3. 敏感输入不得写入日志、Evidence、模板或返回摘要。

## 3. 输出契约（Output Contract）

每次调用至少返回：

```yaml
status: <PASS|FAIL|BLOCKED|NOT_CONFIGURED>
summary: <事实结果>
changed_targets: <明确目标列表或空列表>
evidence: <证据列表或空列表>
error: <结构化错误或-none>
next_action: <有边界的下一动作或-none>
```

- `summary` 只描述已发生且可验证的结果。
- `changed_targets` 必须列出实际修改目标；只读操作使用空列表。
- `error` 必须包含失败位置、原因和可执行修复，不得吞异常。
- `next_action` 不得绕过 Policy、Gate 或人工决策。

## 4. 状态语义（Status Semantics）

| Status | 含义 | 推进规则 |
| --- | --- | --- |
| `PASS` | 动作完成，输出满足合同，Evidence 可验证 | 调用方可以继续检查下一 Gate |
| `FAIL` | 动作已执行，但结果不满足成功条件 | 保留失败证据并进入修复或排错流程 |
| `BLOCKED` | 输入、权限、依赖、批准或前置条件阻止执行 | 解除阻塞前不得推进 |
| `NOT_CONFIGURED` | 必需 Provider、工具、认证或端点未配置 | 调用 Workflow 或 Gate 记录 `BLOCKED` |

禁止将以下情况标记为 `PASS`：

- 动作未执行或只生成了计划；
- Provider 返回未知、超时或不可验证结果；
- 必需检查被 Skip、删除或弱化；
- Evidence 缺失或与本次调用不对应。

## 5. 证据契约（Evidence Contract）

每条 Evidence 至少包含：

```yaml
type: <命令输出-外部能力结果-文件-测试-日志或批准>
source: <命令-外部能力-路径或人员>
timestamp: <ISO-8601-with-timezone>
reference: <稳定标识-路径-URL-或摘要>
summary: <该证据证明的内容>
```

- Evidence 必须能证明对应输出、状态或 Gate 条件，且与本次调用关联。
- 命令证据保留命令、退出状态和必要输出；文件证据保留路径和适用的版本或摘要。
- Provider 证据保留真实响应标识；人工批准保留批准人、时间、范围和决定。
- Evidence 不得包含 Token、密码、私钥或其他秘密；必要时仅保留脱敏引用。

## 6. 安全契约（Safety Contract）

每个 Skill 必须明确：

- 允许的读取与写入范围，以及禁止触碰的目标。
- 执行前置条件、权限需求、幂等性和并发限制。
- 可能的副作用、失败恢复和适用的回滚方法。
- 哪些动作需要人工批准，尤其是破坏性操作、Production 和重大外部状态变更。

执行规则：

1. 先用只读检查解析精确目标，再执行有副作用的动作。
2. 范围或目标不明确时返回 `BLOCKED`；不得扩大授权范围。
3. 破坏性动作必须有明确授权、可验证目标和恢复说明。
4. Production 默认要求人工批准；缺少批准时返回 `BLOCKED`。

## 7. 外部能力契约（Provider Contract）

具体 Skill 必须声明 Provider 就绪条件，例如工具存在、认证有效、端点可达和目标可访问。

当必需 Provider 未配置时：

```yaml
status: NOT_CONFIGURED
summary: <缺失的外部能力或前置条件>
changed_targets: []
evidence:
  - <不含秘密的配置检查>
error: <配置方式或配置不可用原因>
next_action: <一个配置动作或人工动作>
```

调用该 Skill 的 Workflow 或 Gate 必须记录 `BLOCKED`。禁止降级为虚构结果、默认成功或跳过必需验证。

## 8. 脚本与随附文件

脚本仅在无法用已有原生能力清晰完成动作时添加，且只能位于所属 Skill 目录：

```text
.agents/skills/<skill-name>/scripts/
```

相关模板和示例也只能位于同一具体 Skill 的 `templates/` 和 `examples/`。不得创建：

```text
scripts/
.agents/scripts/
.agents/skills/scripts/
```

脚本必须遵守同一 Input、Output、Evidence 和 Safety 合同；脚本存在本身不构成执行成功证据。
