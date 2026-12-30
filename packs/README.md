# 模块化能力包（Packs）

`packs/` 用于存放**与具体技术栈、公司底层包或特定工程门禁相关的规范**，与 `core/` 通用方法论彻底解耦。

## 核心规则：不勾选、不加载、不强检

- 项目通过根目录的 `project-profile.yaml` 显式声明启用哪些 Pack 以及 Pack 内部的哪些子能力（`submodules`）。
- **未在 `project-profile.yaml` 中启用的 Pack 或子能力，AI 不得读取其文档，也不得将其检查项强加给当前项目。**

## 内置 Packs

| Pack ID | 适用场景 | 可裁剪子能力示例 |
| :--- | :--- | :--- |
| `nja-core` | 依赖公司 `nja-saas-core` 底层包的前后端项目 | `core`, `base`, `flow`, `todo`, `message`, `fs`, `print`, `security`, `vue2-ui`, `liquibase`, `zentao` |
| `springboot-mp` | Spring Boot 3 + MyBatis-Plus 独立后端项目 | `three-tier`, `security-baseline`, `arch-cycle-check` |
| `vue3-ep` | Vue 3 + Element Plus + Vite 前端项目 | `prototype-contract`, `vitest-coverage`, `frontend-security` |
| `verify-loop` | ECC 风格六阶段自动化验证门禁 + 浏览器 E2E 巡检 | `build`, `typecheck`, `lint`, `test-coverage`, `security-scan`, `browser-e2e` |

## 新增自定义 Pack

在 `packs/<your-pack>/` 下新增 `pack.yaml` 与 `rules.md`，即可在任意项目的 `project-profile.yaml` 中启用。
