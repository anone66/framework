# Pack 规则：Vue 3 + Element Plus（vue3-ep）

> 仅当 `project-profile.yaml` 启用 `vue3-ep` 时生效。

## 1. 组件与状态纪律
- 单 `.vue` 文件建议控制在 300～400 行内；复杂状态与请求逻辑抽离至 `composables/` 或 `api/`。
- 开启严格类型检查（`vue-tsc --noEmit`），禁止随意用 `any` 掩盖接口契约问题。
- 所有列表/详情页必须显式处理四种界面态：**加载中、空态、错误态、权限不足态**。

## 2. 前端安全红线
- 禁止使用未净化的 `v-html` 渲染用户输入或后端不可信文本。
- 禁止在 `localStorage` / `sessionStorage` 明文存储会话令牌、凭据或高敏业务草稿（除非项目 ADR 明确允许）。
- 若项目要求内网离线运行，构建产物不得引用任何外部 CDN 资源。

## 3. 原型与测试
- 若启用 `prototype-contract` 且仓库存在高保真原型，界面布局与关键交互以原型和接口契约为准，不擅自发明未约定样式。
- 表单校验、状态切换与关键页面逻辑需有 Vitest 测试，交付前确保 `typecheck` + `lint` + `build` 全绿。
