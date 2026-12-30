# Personal AI-Dev Framework (v1.2)

一套面向个人与小团队的**模块化、工具可选（Antigravity / Claude Code / Codex / Cursor 四选一或任意多选）、零运行时外链**的 AI 研发框架。

它以**让 AI 随项目迭代真正理解业务本质**为核心目标，打通「老项目冷启动建档 → 需求分析 → 多方案设计 → 编码复用公共组件/公共方法/公共 Jar → 测试方案与最终验收 → 业务记忆反哺」完整闭环：
- **吸收 NJA 框架**：分层知识库先查后问、能力注册表、`排除项`硬约束、公共组件与公共底层包规范、验收后知识反哺。
- **吸收 ECC（Everything Claude Code）**：文档权威顺序、ADR 决策驱动、上下文切片装载、TDD、独立只读对抗评审、一键六阶段自动化门禁。
- **v1.1～v1.2 核心架构升级**：
  1. **工具四选一或任意多选（`enabled_tools`）**：按项目自由选择 `antigravity` / `claude` / `codex` / `cursor` 中的一个或多个，**只生成所选工具的原生目录与文件，绝不混杂污染**；取消某个工具后 `--sync` 自动安全清理旧托管文件。
  2. **母版编译进项目内部（零外链衰减）**：本仓库作为上游母版，执行 `init-project.py` 时将裁剪后的协作纪律、阶段工作流与编码规范直接编译进目标项目原生目录，摆脱外层绝对路径与沙箱限制。
  3. **NJA 底层文档按子模块裁剪同步**：启用 `nja-core` 并指定 `--nja-source`（或 `source_root`）后，`--sync` 自动只将勾选子模块的 `*-使用说明.md`、代码规范与（勾选 `vue2-ui` 时）前端公共组件文档同步至目标项目 `docs/standards/nja/`，剔除 46M 指南、旧版冲突规则与未启用模块。
  4. **老项目冷启动建档（`ai-dev-onboard`）**：脚本接入后由 AI 执行一次 15~20 分钟冷启动建档（全局一次建骨，模块按需长肉），自动扫描 `pom.xml`/`package.json`/公共组件/公共方法/核心业务实体，生成 `docs/standards/` 与薄版 `docs/domain/` 初稿供人纠偏，再跑 `--sync` 固化。

---

## 目录结构

```text
framework/
├── README.md                          # 本文件
├── CHANGELOG.md                       # 框架版本与迭代记录
├── core/                              # Layer 1：零技术栈绑定的通用方法论母版
│   ├── AGENTS-CORE.md                 # 核心协作总纲
│   ├── triage.md                      # S/M/L 分级路由 + 新/老项目起手式
│   ├── knowledge-protocol.md          # 知识库先查后问 + 排除项 + 归档反哺协议
│   ├── human-checkpoints.md           # 人在回路 2+1 轻卡点模板
│   ├── workflows/                     # 冷启动建档（00）+ 五阶段标准工作流（01~05）
│   └── reviewers/                     # 独立只读对抗评审角色
├── packs/                             # Layer 2：按项目声明按需编译的能力包（支持前后端拆层）
│   ├── nja-core/                      # NJA 底层平台（支持按子模块裁剪同步文档至 docs/standards/nja/）
│   ├── springboot-mp/                 # Spring Boot 3 + MyBatis-Plus 后端工程与安全包
│   ├── vue3-ep/                       # Vue 3 + Element Plus 前端工程包
│   └── verify-loop/                   # 六阶段一键门禁 + TDD + 浏览器 E2E 包
├── project-template/                  # Layer 3：目标业务项目初始化骨架（含 docs/domain 与 docs/standards）
└── scripts/
    └── init-project.py                # 按工具编译、NJA 文档裁剪与安全同步脚本（零第三方依赖）
```

---

## 快速开始：接入一个新项目或老项目

### 1. 脚本初始化（四选一或选多，支持 NJA 源仓库按需裁剪）

```bash
# 示例 A：前后端同仓老项目，只用 Cursor（绝不生成 AGENTS.md / CLAUDE.md）
python3 scripts/init-project.py \
  --target /path/to/your-fullstack-app \
  --name "示例业务系统" \
  --type legacy \
  --layout fullstack \
  --backend-path backend \
  --frontend-path frontend \
  --tools cursor \
  --packs springboot-mp,vue3-ep,verify-loop

# 示例 B：NJA 老项目，同时启用 Antigravity + Claude Code，并按勾选子模块裁剪同步 NJA 文档进项目内
python3 scripts/init-project.py \
  --target /path/to/your-nja-app \
  --name "NJA 业务系统" \
  --type legacy \
  --tools antigravity,claude \
  --packs nja-core,verify-loop \
  --nja-source /home/nonoone/workFile/workCode/newIdentity/cursorTool/nja-project-cursor-framework
```

### 2. 老项目冷启动建档（老项目必做一次，15~20 分钟）
打开目标项目，让 AI 执行 **`ai-dev-onboard`（项目冷启动建档）**：
1. 自动扫描 `pom.xml`/`build.gradle`/公共工具类与 `package.json`/公共组件，起草 `docs/standards/backend-common.md` 与 `frontend-common.md`，并核对 `project-profile.yaml` 的子模块勾选；
2. 自动扫描核心实体、状态枚举与主路由，起草薄版 `docs/domain/{glossary,invariants,journeys}.md`；
3. 你花 5~10 分钟纠偏（删掉废弃组件/工具、补上代码里看不出来的历史隐性坑）。

### 3. 同步编译固化进原生规则目录
每次完成冷启动或修改 `project-profile.yaml`、`docs/domain/`、`docs/standards/` 后运行：

```bash
python3 scripts/init-project.py --target /path/to/your-project --sync
```

> 若后续在 `project-profile.yaml` 中取消了某个工具或 NJA 子模块，`--sync` 会自动清理对应托管文件，**绝不误删业务代码或手写文档**。

---

## 四端工具编译产物对照（选哪个才生成哪个）

| 工具 (`--tools`) | 常驻核心（内联铁律 + 业务摘要） | 编码阶段规范（公共组件/方法/Jar） | 阶段工作流（含冷启动建档 + 五阶段） |
| :--- | :--- | :--- | :--- |
| **`cursor`** | `.cursor/rules/00-ai-core.mdc` (`alwaysApply: true`) | `.cursor/rules/10-backend-standards.mdc` & `20-frontend-standards.mdc`（按前后端 `globs` 自动触发） | `.cursor/rules/30~34-workflow-*.mdc`（按阶段描述自动触发） |
| **`claude`** | `CLAUDE.md` | `.claude/rules/backend-standards.md` & `frontend-standards.md`（按 `paths` 自动触发） | `.claude/skills/ai-dev-*/SKILL.md`（原生渐进式加载） |
| **`antigravity`** | `AGENTS.md` | 同仓时生成 `<backend_path>/AGENTS.md` & `<frontend_path>/AGENTS.md`（进目录自动生效）；单仓时生成 `.agents/skills/ai-dev-*-standards/SKILL.md` | `.agents/skills/ai-dev-*/SKILL.md`（原生渐进式加载） |
| **`codex`** | `AGENTS.md` | 同上（Codex 原生支持目录层级 `AGENTS.md` 自动叠加 + `.agents/skills/`） | `.agents/skills/ai-dev-*/SKILL.md` |

---

## 如何持续迭代本框架

每次项目阶段结束时，花 5 分钟填写目标项目的 `docs/retro/` 复盘卡：
1. **哪条规则太重、被你绕过了？** → 下沉到可选 Pack，或从 S/M 级中移除。
2. **AI 哪次又“为了完成而完成”了？** → 提炼成一条硬门禁或红线，写入 `core/reviewers/` 或对应 Pack。
3. **本框架升级后如何推广到已有业务项目？** → 在业务项目运行一次 `init-project.py --target <项目> --sync` 即可平滑升级托管规则，完全保留项目已有的 `docs/domain/` 与 `docs/standards/`。
