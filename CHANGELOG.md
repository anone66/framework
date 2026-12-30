# Changelog

记录本个人 AI 开发框架的演进历史。每次从真实项目复盘（`docs/retro/`）中发现流程摩擦或 AI 盲区，均在此记录改进项。

## [v1.2.0] - 2026-12-30

### 新增：老项目冷启动建档 + NJA 架构文档按子模块裁剪同步
- **老项目冷启动建档工作流（`core/workflows/00-onboard-project.md` → `ai-dev-onboard`）**：
  - 填补脚本接入后与首次业务开发之间的空窗，采用“全局一次建骨，模块按需长肉”策略，15~20 分钟自动盘点后端公共 Jar/公共方法、前端公共组件（`docs/standards/`）与薄版业务大脑（`docs/domain/`），人纠偏后跑 `--sync` 固化。
  - 自动编译为各所选工具的原生入口（Cursor `30-workflow-onboard.mdc`、Claude `.claude/skills/ai-dev-onboard/SKILL.md`、Antigravity/Codex `.agents/skills/ai-dev-onboard/SKILL.md`）。
- **NJA 架构文档按子模块裁剪同步至项目内 `docs/standards/nja/`**：
  - 新增 `--nja-source` 参数与 `pack_options.nja-core.source_root` 配置。
  - `--sync` 自动从本地 `nja-project-cursor-framework` 仅提取 `enabled_submodules` 勾选模块的 `*-使用说明.md`、规范及（勾选 `vue2-ui` 时）前端公共组件文档，生成项目专属 `docs/standards/nja/INDEX.md`，彻底剔除 46M 指南、旧版冲突规则与未启用模块。
  - 支持取消勾选子模块或停用 `nja-core` 时自动安全清理旧文档；且团队协作者拉取已提交 `docs/standards/nja/` 的仓库后，即使本机无 NJA 源仓库也可无缝运行 `--sync`。

## [v1.1.0] - 2026-12-30

### 架构升级：按工具独立编译 + 零外链衰减 + 前后端同仓原生触发
- **工具四选一或任意多选（`enabled_tools` / `--tools`）**：支持按项目独立选择 `antigravity`、`claude`、`codex`、`cursor` 之一或多个，只生成所选工具的原生目录与规范文件，彻底消除多工具混杂污染；停用工具后 `--sync` 自动清理带托管标记的旧文件。
- **母版编译进项目内部（消除外层绝对路径与多跳衰减）**：将 `core/` 协作总纲、S/M/L 分级、2+1 卡点、工作流与独立评审角色直接编译至目标项目原生目录（`.cursor/rules/`、`CLAUDE.md`+`.claude/`、`AGENTS.md`+`.agents/skills/`），摆脱跨工作区沙箱限制。
- **活业务本质自动内联**：执行 `--sync` 时自动从目标项目 `docs/domain/invariants.md` 与 `glossary.md` 提炼核心业务不变量与术语摘要并内联进常驻入口，让 AI 每次会话自带真实业务认知。
- **前后端同仓（Monorepo）与编码公共资产分层触发**：
  - 新增 `project.layout`（`fullstack` / `backend-only` / `frontend-only` / `multi-repo`）及自动目录探测。
  - 新增 `project-template/docs/standards/{backend,frontend}-common.md`（登记前端公共组件、后端公共方法、公共 Jar 依赖），拆分 `packs/nja-core/{backend,frontend}-rules.md`。
  - Cursor 生成前后端 `globs` 规则、Claude Code 生成 `paths` 规则、Antigravity/Codex 在同仓场景自动生成 `<backend_path>/AGENTS.md` 与 `<frontend_path>/AGENTS.md`。

## [v1.0.0] - 2026-12-30

### 初始架构确立
- **三层解耦**：`core/`（零技术栈内核）+ `packs/`（按需挂载能力包）+ `project-template/`（项目活业务大脑）。
- **S / M / L 三级分流与新老项目双入口**：解决大需求漏评审、小需求流程过重的问题。
- **人机角色翻转**：确立 `01-discover-and-propose` 反向拷问与 1 页《决策简报》范式，AI 先深度调研与多方案推演，人负责质疑与裁决。
- **2+1 轻人工卡点**：在 ECC 高自动化流水线基础上增加《决策简报》《实现导览与脆弱点报告》《迭代复盘卡》，避免高完成度下的认知脱节。
- **首批内置 Packs**：`nja-core`（支持按模块裁剪）、`springboot-mp`、`vue3-ep`、`verify-loop`。

---

## 迭代待观察清单（v1.x 演化方向）
- [ ] 在真实老项目中试跑 S/M/L 分级，验证 M 级是否仍偏重。
- [ ] 根据实际使用反馈，补充更多细粒度 Pack（如前端自动化 E2E Playwright Pack、特定数据库迁移 Pack）。
- [ ] 检验《实现导览与脆弱点报告》是否真能在 5 分钟内帮助建立系统心智模型，必要时精简格式。
