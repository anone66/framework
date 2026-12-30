# 前端公共组件、通用封装与编码约束（Frontend Common）

> 本文件登记**本项目实际可用**的前端公共组件、Hooks/Composables、请求与字典封装。
> 执行 `init-project.py --sync` 时，本文件会自动编译进前端编码触发规则（Cursor `.mdc` / Claude `.claude/rules/` / Antigravity & Codex 前端规则），让 AI 写前端页面时优先复用公共组件，避免重复造轮子。

## 1. 前端公共组件清册

| 组件名 | 引入路径 | 核心 Props / Slots / Events | 适用场景与注意事项 |
| :--- | :--- | :--- | :--- |
| _示例：`ProTable`_ | _`@/components/ProTable`_ | _`columns`, `request`, `#toolbar`_ | _所有标准列表页必须复用，禁止手写裸表格分页_ |

## 2. 通用方法 / Composables / 请求封装

| 名称 | 引入路径 | 用途与注意事项 |
| :--- | :--- | :--- |
| _示例：`request.post(...)`_ | _`@/utils/request`_ | _自动注入 Token 与统一错误弹窗，禁止直接裸用 axios_ |

## 3. 本项目前端特殊约束 / 避坑记录

- _（例如：权限指令 `v-perm` 用法、字典拉取 Hook、主题变量、离线资源限制等）_
