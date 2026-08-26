# Agent Harness Console 设计

## 目标

在不改变现有 Harness 目录、协议和 Source of Truth 的前提下，为 `agent-harness` 增加一个可删除的本地 Web Console。所有新增的实现、配置、文档与测试均位于 `console/`；删除 `console/` 后，现有 `.agents/`、`docs/`、`work/`、`repos/`、`worktrees/` 仍按原规则独立工作。

## 产品结构

Console 使用固定左右栏布局。左侧只有五个一级导航：概览、项目、需求、流程与规范、系统；右侧为大面积工作区。

### 概览

展示当前 Harness 分支/业务、项目数、需求数和初始化状态。未处于 `feature/<business-id>` 时优先引导创建业务；业务创建后优先引导导入项目。

### 项目

直接读取 `docs/system/services.yaml` 和本地 `repos/<service>/`。项目导入动作遵守现有 Repository Onboarding 边界：登记 Service、验证/同步 Repository；无法确认 Deployment Runbook 时如实保持 `BLOCKED`，不生成占位 Runbook。

### 需求

直接映射 `work/requirements/<REQ-ID>/` 的既有模型，不创建第二套数据结构：

`Requirement -> Solution -> Milestone -> Issue -> Plan`。

需求详情同时展示 `requirement.md`、`solution.md`、`milestones/`、`issues/`、`plans/` 与按需存在的 Decision/Release。文件不存在表示尚未推进到该阶段，不视为错误。

### 流程与规范

直接读取 `.agents/`：Workflows、Policies、Roles、Skills、Templates。列表和文档查看器只做可视化；原 Markdown 始终是权威来源。

### 系统

直接读取 `docs/`，展示 System Knowledge（Services、Environments、Domains）、Architecture、Design、RFC、ADR、Testing、Runbooks、Postmortems。Console 不展示 `dependencies.yaml`。

## 技术方案

- Node.js 20+，仅使用内置模块；不引入 npm 运行时依赖。
- `console/server.mjs` 提供本地 HTTP API 与静态资源服务，默认仅监听 `127.0.0.1`。
- `console/lib/` 负责 Git 与 Harness 文件读取/解析；UI 不直接读写 Harness 文件。
- `console/public/` 使用原生 HTML/CSS/JavaScript，实现左右栏和各视图。
- 所有写动作必须通过明确 API 触发，并在执行前检查 Git 工作区和目标范围。

## 数据与 Source of Truth

Console 不维护业务数据库。运行时状态只允许写入被 `.gitignore` 排除的 `console/.runtime/`，且不得作为 Harness Source of Truth。

- 项目：`docs/system/services.yaml` + `repos/<service>/` Git Evidence。
- 需求：`work/requirements/` 中各对象自己的 Markdown。
- 流程规范：`.agents/`。
- 系统知识：`docs/`。
- Git/Branch：真实 Git 命令结果。

## 业务创建

创建业务仅创建并切换到 `feature/<business-id>`。`business-id` 必须是小写 kebab-case。基线分支按本地真实 Git 解析：优先已存在 `master`，否则 `main`；如果当前仓库状态不安全则返回 `BLOCKED`，不强行切分支。

## 项目导入

导入项目要求当前处于 `feature/<business-id>`：

1. 校验 Service ID 和 Repository；
2. 使用 `git ls-remote` 验证 Repository；
3. 新增 `docs/system/services.yaml` 的 Service 映射；
4. Clone 或核对 `repos/<service>/`；
5. 提交 Service 注册变更；
6. 检查 `docs/runbooks/<service>-deployment.md`；不存在时返回 `BLOCKED`，说明仍需按现有 Repository Onboarding 完成 Deployment Runbook，不伪造成功。

## 安全边界

- Console 启动本身不修改 Harness。
- 删除 `console/` 不影响 Harness 的既有运行规则。
- Console 不修改 `.agents/`、`docs/`、`work/` 的结构或规范正文。
- 只有用户主动执行“创建业务/导入项目”等按钮时，才产生与该动作一致的 Git/Repository 副作用。
- 不使用 `git reset --hard`、force push 或强制清理。
- 文档 API 限制在 `.agents/`、`docs/`、`work/` 三个只读根目录，拒绝路径穿越。

## 验收

1. `npm test` 全部通过。
2. `npm start` 可在本地打开 Console。
3. 左侧只包含：概览、项目、需求、流程与规范、系统。
4. 需求页能读取 Requirement/Solution/Milestone/Issue/Plan。
5. 流程与规范页能读取 `.agents/` 五类内容。
6. 系统页不展示 dependencies。
7. Git diff 中除 `console/` 外没有新增或修改文件。
