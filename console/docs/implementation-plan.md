# Agent Harness Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `console/` 内实现一个可删除、无外部运行时依赖的 Agent Harness 本地可视化 Console。

**Architecture:** Node.js 本地 HTTP Server 通过受限的 Git/Filesystem Adapter 读取现有 Harness Source of Truth，静态 Web UI 只消费 API。业务创建和项目导入是显式写动作，其余主要页面保持只读。

**Tech Stack:** Node.js 20+ built-ins、HTML、CSS、Vanilla JavaScript、Node Test Runner。

**Spec:** `console/docs/design.md`

## Global Constraints

- 所有新增文件必须位于 `console/`。
- 不修改现有 Harness 目录结构和规范正文。
- 不展示 `docs/system/dependencies.yaml`。
- 默认监听 `127.0.0.1`。
- 不引入 npm 运行时依赖。
- 所有未知/未配置状态必须如实显示，不伪造 PASS。

---

### Task 1: Harness reader and metadata parser

**Files:** `console/lib/harness.mjs`, `console/tests/harness.test.mjs`

- [ ] 先写读取 services、Requirement 结构和安全文档路径的失败测试。
- [ ] 运行测试确认因模块缺失而失败。
- [ ] 实现最小 Harness reader。
- [ ] 运行测试至通过。

### Task 2: Git business/project actions

**Files:** `console/lib/git.mjs`, `console/tests/git.test.mjs`

- [ ] 在临时 Git 仓库中写业务 ID 校验、基线分支检测、业务分支创建/切换的失败测试。
- [ ] 写 services YAML 序列化和安全项目导入前置检查测试。
- [ ] 实现最小 Git Adapter，不使用破坏性命令。
- [ ] 运行测试至通过。

### Task 3: HTTP API and static server

**Files:** `console/server.mjs`, `console/tests/server.test.mjs`

- [ ] 写 `/api/state`、`/api/requirements`、`/api/catalog`、`/api/document` 的失败测试。
- [ ] 实现 JSON API、错误状态和静态文件服务。
- [ ] 运行测试至通过。

### Task 4: Console UI

**Files:** `console/public/index.html`, `console/public/styles.css`, `console/public/app.js`

- [ ] 写静态结构检查测试，确保仅有五个一级导航并存在左右栏。
- [ ] 实现概览、项目、需求、流程与规范、系统五个视图。
- [ ] 实现需求的 Requirement/Solution/Milestone/Issue/Plan 详情导航。
- [ ] 实现流程与规范五类二级 Tab，以及系统目录展示（排除 dependencies）。
- [ ] 实现创建业务和导入项目表单，明确显示 PASS/BLOCKED/FAIL。
- [ ] 运行全部测试。

### Task 5: Packaging and isolation verification

**Files:** `console/package.json`, `console/README.md`, `console/.gitignore`

- [ ] 添加 `npm start`、`npm test`。
- [ ] 写启动、删除、权限和副作用说明。
- [ ] 执行 `npm test`。
- [ ] 确认最终提交的全部路径均以 `console/` 开头。
