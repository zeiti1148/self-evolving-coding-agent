# Transfer Dashboard Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在现有前端展示真实三组迁移实验并上传 GitHub。

**Architecture:** Python 白名单导出器将真实运行投影为可公开 JSON；Vue 数据模块计算比较；独立视图提供筛选和证据展开，宿主路由区分真实快照与模拟状态。

**Tech Stack:** Python、Vue 3、TypeScript、Vitest、Playwright；无新运行依赖。

**Spec:** `docs/superpowers/specs/2026-12-02-transfer-dashboard-design.md`

- [x] 实现可校验导出器、快照和聚合函数，验证原始数据一致性与脱敏。
- [x] 实现结果页、筛选和证据交互，并运行有意义的交互测试。
- [x] 接入导航与路由，兼容现有移动端和深色主题，区分真实快照与模拟数据。
- [x] 执行前端全量测试、构建、浏览器检查，修复可见问题。
- [ ] 在独立发布目录组装本任务改动，检查公开资料与提交范围，提交上传并核验远端。
