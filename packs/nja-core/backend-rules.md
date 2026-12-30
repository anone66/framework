# 后端编码规范：NJA 底层平台公共方法与公共 Jar（nja-core）

> 仅在后端编码阶段生效，且**严格限于 `project-profile.yaml` 中已勾选的后端子模块**。

## 1. 先查公共依赖与公共方法，禁止重复造轮子
- 编码前先查阅 `<docs_root>/INDEX.md` 及对应已启用模块的 `*-使用说明.md`：
  - 会话、字典、序列号、日志（`LogUtil`）优先使用 `nja-saas-core`（启用 `java-core` 时）。
  - 基础 REST、登录态、组织树、附件 CRUD 优先使用 `nja-saas-core-base`（启用 `java-base` 时）。
  - 审批流申请/待办/已办分页走 `FlowUtil`（启用 `java-flow` 时）；首页/门户聚合待办走 `nja-saas-core-todo`（启用 `java-todo` 时），**严禁混淆两类待办**。
  - 消息/短信、文件存储、打印、数据安全、AI 提取、预审等仅在对应子模块启用时按官方 Jar 依赖与方法签名调用。

## 2. 强制红线
- **禁止虚构或假设未实现能力**：凡 `*-使用说明.md` 中「已知实现注意事项」标明未实现或受限的接口/参数，严禁直接调用或假设生效。
- **包路径与继承链**：遵循 `<docs_root>/backend/架构分层与代码风格.md` 与 `<docs_root>/backend/后端规范.md`（若本项目有定制包名或基类，以 `docs/standards/backend-common.md` 为准）。
- **未勾选即禁入**：未启用 `liquibase` 时不生成 Liquibase 脚本；未启用 `java-flow` 时不套用请假 12870 模板；未启用 `java-print`/`java-fs` 时不引入对应依赖。
