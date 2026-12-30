# Personal AI-Dev Framework (v1.0)

一套面向个人与小团队的**模块化、跨工具（Cursor / Claude Code / Codex / Antigravity）AI 研发框架**。

它融合了两种实战范式的长处，并专门修复了各自的痛点：
- **吸收 NJA 框架**：分层知识库先查后问、能力注册表、`排除项`硬约束、验收后知识反哺。
- **吸收 ECC（Everything Claude Code）**：文档权威顺序、ADR 决策驱动、上下文切片装载、TDD、独立只读对抗评审、一键六阶段自动化门禁。
- **新增核心补丁**：
  1. **S / M / L 三级分流 + 新/老项目双入口**：小需求不走重瀑布，大需求不省关键评审。
  2. **按需裁剪（`project-profile.yaml` + `packs/`）**：只挂载当前项目真正用到的技术栈和框架能力，未启用的规范彻底不加载、不强检。
  3. **人机角色翻转**：AI 先读库、排冲突、做多方案推演，带着 **1 页《决策简报》** 找你评审；你只负责质疑、定边界、做裁决。
  4. **2+1 轻人工卡点**：保留高自动化交付，同时通过「决策简报 → 交付导览与脆弱点 → 迭代复盘」，让你对项目始终有真实掌控感与持续沉淀。

---

## 目录结构

```text
ai-dev-framework/
├── README.md                          # 本文件
├── CHANGELOG.md                       # 框架版本与迭代记录
├── core/                              # Layer 1：零技术栈绑定的通用方法论内核
│   ├── AGENTS-CORE.md                 # 核心协作总纲
│   ├── triage.md                      # S/M/L 分级路由 + 新/老项目起手式
│   ├── knowledge-protocol.md          # 知识库先查后问 + 排除项 + 归档反哺协议
│   ├── human-checkpoints.md           # 人在回路 2+1 轻卡点模板
│   ├── workflows/                     # 五阶段标准工作流
│   └── reviewers/                     # 独立只读对抗评审角色
├── packs/                             # Layer 2：按项目声明按需挂载的能力包
│   ├── nja-core/                      # NJA 底层包模块化适配（子能力可单独开关）
│   ├── springboot-mp/                 # Spring Boot 3 + MyBatis-Plus 工程与安全包
│   ├── vue3-ep/                       # Vue 3 + Element Plus 前端包
│   └── verify-loop/                   # 六阶段一键门禁 + TDD + 浏览器 E2E 包
├── project-template/                  # Layer 3：业务项目初始化骨架（活业务大脑）
└── scripts/
    └── init-project.py                # 初始化与四端适配同步脚本
```

---

## 快速开始：接入一个新项目或老项目

```bash
# 1. 初始化项目骨架并按需启用能力包（不会覆盖项目已有文件）
python3 scripts/init-project.py \
  --target /path/to/your-project \
  --name "示例业务系统" \
  --type legacy \
  --packs nja-core,verify-loop

# 2. 编辑目标项目根目录生成的 project-profile.yaml，精细开关子能力与排除项

# 3. 同步刷新四端薄入口（AGENTS.md / CLAUDE.md / .cursor/rules/00-ai-framework.mdc）
python3 scripts/init-project.py --target /path/to/your-project --sync
```

---

## 四端工具怎么配合用（一份大脑，多端互补）

所有项目规范与业务记忆都沉淀在目标仓库的 `project-profile.yaml`、`AGENTS.md` 和 `docs/domain/` 中，四端读取同一份真相：

| 工具 | 最适合承担的环节 | 使用方式 |
| :--- | :--- | :--- |
| **Antigravity** | 需求反向拷问、复杂任务规划、多 Subagent 并行审计、内置浏览器 E2E 巡检 | 读 `AGENTS.md`；需求探索配合 `/grill-me`、`/plan`，沉淀通用习惯配合 `/learn` |
| **Claude Code** | 长上下文老项目考古、跨文件架构推理与 TDD 深度实现 | 自动读薄入口 `CLAUDE.md`（指向 `AGENTS.md`） |
| **Cursor** | IDE 内精细编码、高密度 Diff 审阅、局部精修与交互式调试 | 自动加载 `.cursor/rules/00-ai-framework.mdc` |
| **Codex** | 独立异步任务实现、或作为**跨模型第二视角**执行独立设计与代码审计 | 读 `AGENTS.md` 与 `core/reviewers/*.md` |

---

## 如何持续迭代本框架

每次项目阶段结束时，花 5 分钟填写目标项目的 `docs/retro/` 复盘卡：
1. **哪条规则太重、被你绕过了？** → 下沉到可选 Pack，或从 S/M 级中移除。
2. **AI 哪次又“为了完成而完成”了？** → 提炼成一条硬门禁或红线，写入 `core/reviewers/` 或对应 Pack。
3. **有哪些反复教 AI 的通用习惯？** → 合并回 `core/`，并在 [CHANGELOG.md](CHANGELOG.md) 记录版本演进。
