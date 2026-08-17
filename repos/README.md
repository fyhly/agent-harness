# 仓库基准（Repositories）

`repos/<service>/` 是 [`docs/system/services.yaml`](../docs/system/services.yaml) 的本地物化结果，供 Agent
查证真实实现、调用关系和影响范围。每个服务保留自己的独立 Git 历史；外层 Workspace 不是 Monorepo，
也不使用 Git Submodule。

```text
services.yaml
→ Repository Onboarding
→ repos/<service>/
```

配置只保存 `<service>: <repository>`。本地路径固定为 `repos/<service>/`，默认分支从 Remote HEAD
读取，部署说明固定为 `docs/runbooks/<service>-deployment.md`，不得重复配置。

## 规则

1. `repos/` 的代码工作区只作基准视图，不直接实施 Work Item 变更；实际开发位于
   [`worktrees/`](../worktrees/README.md)。
2. 只通过 [Repository Onboarding Workflow](../.agents/workflows/repository-onboarding.md) 按配置 Clone、
   fast-forward 或检查；禁止临时 Clone、`reset --hard`、`clean -fd`、rebase、Force 或覆盖目录。
3. 每个目标必须是独立 Git Repository，Origin 与配置一致，默认分支及 HEAD 与 Remote HEAD 一致，
   工作树干净，且不是符号链接、Submodule、Gitlink 或普通目录。
4. 同一配置重复接入必须幂等；同名不同源、同源不同名、dirty、分叉或路径冲突保持 `BLOCKED`，不得自动修复。
5. 外层 [`.gitignore`](../.gitignore) 忽略服务运行时目录；基准视图不进入外层 Commit。

Repository 接入不修改项目代码、不安装依赖、不运行构建或测试、不创建 PR，也不执行部署。接入完成只表示
Repository 基准与部署 Runbook 已验证就绪。
