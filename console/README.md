# Agent Harness Console

`console/` 是 Agent Harness 的可删除可视化层。它读取现有 Harness 的 Source of Truth，不要求修改 `.agents/`、`docs/`、`work/`、`repos/` 或 `worktrees/` 的结构和规则。

## 启动

要求 Node.js 20+：

```bash
cd console
npm start
```

默认地址：`http://127.0.0.1:4173`。

可选：

```bash
CONSOLE_PORT=8080 npm start
```

默认只监听 `127.0.0.1`。如果主动修改 `CONSOLE_HOST` 暴露到网络，请自行增加访问控制；当前 Console 定位是本地工程工具。

## 页面

左侧固定五个一级导航：

1. 概览：业务初始化与全局状态。
2. 项目：读取 `docs/system/services.yaml` 和 `repos/<service>/`。
3. 需求：读取 `work/requirements/`，展示 `Requirement → Solution → Milestone → Issue → Plan`。
4. 流程与规范：读取 `.agents/workflows|policies|roles|skills|templates`。
5. 系统：读取 `docs/system|architecture|design|rfcs|adr|testing|runbooks|postmortems`；不展示 `dependencies.yaml`。

## 写动作

Console 启动和浏览是只读的。只有点击以下操作才会修改 Harness/Git：

### 创建业务

创建或切换到 `feature/<business-id>`。存在未提交变更时返回 `BLOCKED`，不会强制切换。

### 导入项目

要求当前处于业务分支。Console 会：

1. 验证 Repository；
2. Clone 到现有 Harness 约定的 `repos/<service>/`；
3. 更新并提交 `docs/system/services.yaml`；
4. 检查 `docs/runbooks/<service>-deployment.md`。

如果 Deployment Runbook 不存在，项目会显示 `BLOCKED`。Console 不会猜部署命令，也不会生成占位 Runbook。

## 删除

如果不需要此可视化层：

```bash
rm -rf console
```

删除 `console/` 不会删除或改写现有 Harness 的协议、需求、系统知识或代码仓库。已经由用户主动执行的 Git/Repository 动作属于真实 Harness 操作，不会因删除 Console 自动回滚。

## 测试

```bash
cd console
npm test
```

Console 无 npm 运行时依赖，测试使用 Node.js 自带 `node:test`。
