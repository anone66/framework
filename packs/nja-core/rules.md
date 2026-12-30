# Pack 规则：NJA 底层平台模块化适配（nja-core）

> 仅当项目 `project-profile.yaml` 启用了 `nja-core` 时生效；且**仅对 `pack_options.nja-core.enabled_submodules` 中勾选的子能力生效**。

---

## 1. 按需加载原则（核心瘦身机制）

1. 文档来源路径读取 `pack_options.nja-core.docs_root`（缺省为 `.cursor/` 或本 Pack 默认配置的底层文档仓路径）。
2. 先读 `<docs_root>/docs/框架/registry.yaml` 与 `<docs_root>/docs/框架/INDEX.md`，但**只展开当前项目已启用的 `enabled_submodules` 对应条目**。
3. **显式裁剪**：
   - 未启用 `vue2-ui` → 不强制使用 `main-body`/`setSearch`/`compTable`，也不强制写需求 3.4 / 设计 1.5 前端组件映射。
   - 未启用 `liquibase` → 不强制走 Liquibase Skill 和设计文档第 12 章。
   - 未启用 `java-flow` → 不加载请假 12870 流程模板。
   - 未启用 `zentao` → 不要求禅道 ID 和 `/gen-req <url>` 命名约束。

## 2. 保留的 NJA 黄金约束（对已启用子能力生效）

1. **禁止假设未实现能力**：凡 `<docs_root>/docs/框架/*-使用说明.md` 中「已知实现注意事项」标明未实现或受限的功能，严禁在设计或决策简报中写成框架已支持。
2. **待办严格辨析**（若同时启用 `java-flow` 与 `java-todo`）：业务菜单下的审批待办/已办分页走 `FlowUtil`，仅首页/门户聚合待办走 `nja-saas-core-todo`。
3. **包路径与继承链**：遵循 `<docs_root>/docs/规范/架构分层与代码风格.md`（若本项目有定制包名，以 `project-profile.yaml` 中的覆盖项为准）。
4. **单根三仓兼容**：若项目采用「管理仓 + 项目后端 + 项目前端」结构，代码检索严格限定在 `project-profile.yaml` 声明的前后端路径下。

## 3. 与通用内核的协作方式

- 需求澄清**不再强制走多轮线下 `QA.md` 填空循环**，改走内核 `01-discover-and-propose.md`：AI 先查已启用模块的 `registry` 与「已知实现注意事项」，直接生成《1 页决策简报》交给人评审。
- 验收与归档时，若项目维护 `docs/基线/`（DDL/接口/字典总册），可按需在 `05-archive-and-evolve.md` 中同步回写。
