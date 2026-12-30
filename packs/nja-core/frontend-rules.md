# 前端编码规范：NJA 前端公共组件（nja-core / vue2-ui）

> 仅在项目启用了 `nja-core` 且勾选了 `vue2-ui` 子模块时生效；未勾选 `vue2-ui` 时严禁套用本规则。

## 1. 优先复用平台前端公共组件
- 编写页面前，先查阅 `<docs_root>/INDEX.md` 与 `<docs_root>/frontend/README.md`、`产品-通用组件.md`、`components/`，优先复用：
  - 页面骨架：`main-body`
  - 顶部查询区：`setSearch`
  - 标准列表与分页：`compTable`
  - 以及项目 `docs/standards/frontend-common.md` 中登记的业务公共组件与字典/请求封装。

## 2. 约束与避坑
- 严格遵循公共组件的 props/events 契约与 `<docs_root>/frontend/前端UI规范.md`，不随意复制整套组件源码魔改。
- 未在需求与 `project-profile.yaml` 启用的打印、附件上传、审批按钮组、WebOffice 等组件，**严禁从历史页面拷贝带入**。
