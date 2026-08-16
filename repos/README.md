# 仓库基准（Repositories）

`repos/<service>/` 保存服务的独立 Git Repository，供 Agent 查证真实实现、调用关系和影响范围。
每个服务保留自己的 Git 历史；外层 Workspace 不是 Monorepo，也不使用 Git Submodule。

## 规则

1. `repos/` 的代码工作区只作基准视图，不直接实施 Work Item 变更；实际开发位于
   [`worktrees/`](../worktrees/README.md)。
2. 只接入用户明确提供且可验证的 Repository 来源；没有来源、权限或认证时保持未接入，不 Clone、
   不按目录名猜测服务职责，也不写入 [`docs/system/`](../docs/system/README.md)。
3. 每个 `repos/<service>/` 必须是独立 Git Repository，不登记为外层 Repository 的 Submodule、
   Gitlink 或普通文件。
4. 外层 [`.gitignore`](../.gitignore) 忽略服务运行时目录，只跟踪本说明文件。
5. 基准视图发生未预期修改时停止后续创建，并先报告位置、状态和恢复条件；禁止把基准修改当作
   Issue 实现继续使用。
