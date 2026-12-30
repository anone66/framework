# Pack 规则：六阶段自动化门禁与浏览器巡检（verify-loop）

> 仅当 `project-profile.yaml` 启用 `verify-loop` 时生效。

## 1. 六阶段放行标准
建议在业务项目落地一键脚本（可从本 Pack 的 `verify-template.sh` 复制按需裁剪），M / L 级任务交付前须跑通已启用的阶段：

1. **Build**：构建产物退出码为 0。
2. **Type Check**：类型检查 0 error。
3. **Lint**：静态规则检查 0 error（新增代码 0 warning）。
4. **Test**：相关单元/集成测试 100% PASS（禁止通过删断言或 skip 凑绿灯）。
5. **Security Scan**：快速扫描硬编码密钥、危险函数（如未净化 `v-html`、SQL `${}` 拼接）为 0 命中。
6. **Browser E2E（涉及页面变更时）**：
   - 使用 Playwright 或 AI 浏览器能力（Antigravity 内置浏览器 / `agent-browser`）实测改动页面的主流程、异常提示与权限边界。
   - 检查浏览器 Console 零未捕获报错、关键 API 返回符合预期。

## 2. 汇报纪律
- 门禁报告必须附带**真实执行命令与关键输出摘要**，严禁“理论通过”或“应该没问题”。
- 若因离线/缺环境导致某阶段无法执行，必须显式标为 `SKIPPED（原因）`，由人决定是否放行。
