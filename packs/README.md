# 模块化能力包（Packs）

`packs/` 用于存放**与具体技术栈、公司底层包或特定工程门禁相关的规范**，与 `core/` 通用方法论彻底解耦。

## 核心规则：不勾选、不编译、不强检

- 项目通过根目录的 `project-profile.yaml` 显式声明启用哪些 Pack 以及 Pack 内部的哪些子能力（`submodules`）。
- 执行 `init-project.py --sync` 时，脚本会按 `scope`（`backend` / `frontend` / `fullstack` / `verify`）将**仅已启用的规范**编译进目标项目所选 AI 工具的对应触发层（如 Cursor 的前后端 `globs` 规则、Claude Code 的 `paths` 规则、Antigravity/Codex 的同仓子目录 `AGENTS.md`）。
- **未在 `project-profile.yaml` 中启用的 Pack 或子能力，不会编译进项目规则，AI 不得加载或强检。**

## 内置 Packs

| Pack ID | 作用域 (`scope`) | 适用场景 | 可裁剪子能力示例 |
| :--- | :--- | :--- | :--- |
| `nja-core` | `fullstack`（拆分 `backend-rules.md` + `frontend-rules.md`；支持自动裁剪同步文档至 `docs/standards/nja/`） | 依赖公司 `nja-saas-core` 底层包的前后端项目 | `java-core`, `java-base`, `java-flow`, `java-todo`, `java-message`, `java-fs`, `java-print`, `java-security`, `java-ai`, `java-pre-review`, `vue2-ui`, `vue2-weboffice`, `liquibase`, `zentao` |
| `springboot-mp` | `backend` | Spring Boot 3 + MyBatis-Plus 独立后端项目 | `three-tier`, `security-baseline`, `unit-tdd` |
| `vue3-ep` | `frontend` | Vue 3 + Element Plus + Vite 前端项目 | `sfc-discipline`, `frontend-security`, `prototype-contract`, `vitest-coverage` |
| `verify-loop` | `verify` | ECC 风格六阶段自动化验证门禁 + 浏览器 E2E 巡检 | `build`, `typecheck`, `lint`, `test-coverage`, `security-scan`, `browser-e2e` |

## 与项目自有公共资产配合

除内置 Pack 外，每个业务项目还可在 `docs/standards/backend-common.md`（公共 Jar / 后端公共方法）与 `docs/standards/frontend-common.md`（前端公共组件 / 通用封装）中登记项目专属能力，`--sync` 会将 Pack 规则与项目自有清册合并编译进编码阶段触发规则。
