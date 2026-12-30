# 阶段 05：归档、业务记忆反哺与框架进化（Archive & Evolve）

**核心目标**：让每一次交付都沉淀为**项目 AI 的长期业务理解**与**个人框架的持续进化**，而不是把文档锁进再也不看的归档盒。

---

## 执行步骤

### Step 1：按分级完成增量记录或 OpenSpec 归档
- **S / M 级**：按改动性质写入对应目录并更新该目录索引（借鉴 `国货国运` 轻量编号制）：
  - 新功能 → `docs/features/NNNN-<slug>.md`
  - 现有规则/接口/交互变更 → `docs/changes/NNNN-<slug>.md`
  - Bug 修复 → `docs/bugfixes/NNNN-<slug>.md`
- **L 级**：除上述记录外，执行 OpenSpec 归档（将完成变更归档至 `openspec/changes/archive/` 并更新基线规范）。

### Step 2：活业务记忆反哺（强制门禁）
根据【卡点 2】中人已确认的《业务记忆增量草案》，立即同步更新项目活业务大脑：
- 新增/修正术语 → `docs/domain/glossary.md`
- 新增硬规则 / 发现的老代码历史兼容红线 → `docs/domain/invariants.md`
- 核心状态机/业务主链路变化 → `docs/domain/journeys.md`
- 架构/重大权衡决策 → 确认 `docs/adr/NNNN-<slug>.md` 状态为 `accepted` 且已登记进 `docs/adr/README.md`

### Step 3：阶段末迭代复盘（卡点 +1，里程碑/大需求后必做）
1. AI 基于本阶段实际执行轨迹（哪些步顺畅、哪些规则被跳过、哪些返工是由 AI 盲区造成），在 `docs/retro/YYYY-MM-DD-<topic>.md` 起草 10 行观察。
2. 人花 3～5 分钟补充自己的真实体感与评判。
3. **反哺个人框架**：如果某条经验跨项目通用，提炼为一条具体 PR/修改建议，直接更新到 `ai-dev-framework` 的 `core/`、`packs/` 与 `CHANGELOG.md`（在 Antigravity 中也可配合 `/learn` 沉淀个人偏好）。
