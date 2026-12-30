#!/usr/bin/env python3
"""
Personal AI-Dev Framework 项目接入与四端适配同步脚本（零第三方依赖，仅用 Python 标准库）。

功能：
1. 初始化模式（默认）：
   - 在目标项目安全补齐 project-profile.yaml 与 docs/{domain,adr,features,changes,bugfixes,retro}
   - 不覆盖目标项目已有业务文档，保证老项目零破坏接入
2. 同步模式（--sync 或初始化后自动执行）：
   - 读取目标项目 project-profile.yaml
   - 生成/刷新跨四端统一的薄入口文件：
     * AGENTS.md（通用标准：Antigravity / Codex / 通用 Agent）
     * CLAUDE.md（Claude Code 薄指针，指向 AGENTS.md）
     * .cursor/rules/00-ai-framework.mdc（Cursor alwaysApply 薄指针）
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any


FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ROOT = FRAMEWORK_ROOT / "project-template"
PACKS_ROOT = FRAMEWORK_ROOT / "packs"


def available_packs() -> list[str]:
    if not PACKS_ROOT.exists():
        return []
    return sorted(
        p.name for p in PACKS_ROOT.iterdir()
        if p.is_dir() and (p / "pack.yaml").exists()
    )


def strip_comment_and_quotes(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    if "#" in s:
        s = s.split("#", 1)[0].strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    return s


def parse_profile(profile_path: Path) -> dict[str, Any]:
    """解析受控结构的 project-profile.yaml，无须依赖 PyYAML。"""
    data: dict[str, Any] = {
        "framework_root": str(FRAMEWORK_ROOT),
        "project": {
            "name": profile_path.parent.name,
            "type": "legacy",
            "backend_path": "",
            "frontend_path": "",
        },
        "enabled_packs": [],
        "disabled_features": [],
        "pack_options": {},
    }

    lines = profile_path.read_text(encoding="utf-8").splitlines()
    section: str | None = None
    current_pack: str | None = None
    current_pack_list_key: str | None = None

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))

        if indent == 0:
            current_pack = None
            current_pack_list_key = None
            if ":" in stripped:
                key, val = stripped.split(":", 1)
                key = key.strip()
                val = strip_comment_and_quotes(val)
                if key == "framework_root" and val:
                    data["framework_root"] = val
                    section = None
                elif key in ("project", "enabled_packs", "disabled_features", "pack_options"):
                    section = key
                    if val == "[]":
                        if key in ("enabled_packs", "disabled_features"):
                            data[key] = []
                else:
                    section = None
            continue

        if section == "project" and indent >= 2 and ":" in stripped:
            key, val = stripped.split(":", 1)
            data["project"][key.strip()] = strip_comment_and_quotes(val)
        elif section in ("enabled_packs", "disabled_features") and stripped.startswith("- "):
            item = strip_comment_and_quotes(stripped[2:])
            if item:
                data[section].append(item)
        elif section == "pack_options":
            if indent == 2 and stripped.endswith(":"):
                current_pack = stripped[:-1].strip()
                data["pack_options"].setdefault(current_pack, {})
                current_pack_list_key = None
            elif current_pack and indent == 4 and ":" in stripped:
                key, val = stripped.split(":", 1)
                key = key.strip()
                val_clean = strip_comment_and_quotes(val)
                if val.strip() == "":
                    data["pack_options"][current_pack][key] = []
                    current_pack_list_key = key
                else:
                    data["pack_options"][current_pack][key] = val_clean
                    current_pack_list_key = None
            elif current_pack and current_pack_list_key and indent >= 6 and stripped.startswith("- "):
                item = strip_comment_and_quotes(stripped[2:])
                if item:
                    data["pack_options"][current_pack][current_pack_list_key].append(item)

    return data


def copy_template_skeleton(target: Path, project_name: str, project_type: str, packs: list[str], force: bool) -> list[str]:
    created: list[str] = []
    target.mkdir(parents=True, exist_ok=True)

    # 1. project-profile.yaml
    profile_dest = target / "project-profile.yaml"
    if force or not profile_dest.exists():
        tpl = (TEMPLATE_ROOT / "project-profile.yaml").read_text(encoding="utf-8")
        if packs:
            packs_yaml = "\n".join(f"  - {p}" for p in packs)
        else:
            packs_yaml = "  # - springboot-mp"
        content = (
            tpl.replace("{{FRAMEWORK_ROOT}}", str(FRAMEWORK_ROOT))
            .replace("{{PROJECT_NAME}}", project_name)
            .replace("{{PROJECT_TYPE}}", project_type)
            .replace("{{ENABLED_PACKS_YAML}}", packs_yaml)
        )
        profile_dest.write_text(content, encoding="utf-8")
        created.append(str(profile_dest.relative_to(target)))

    # 2. docs/ skeleton (never overwrite existing project docs unless --force)
    docs_src = TEMPLATE_ROOT / "docs"
    for src_file in sorted(docs_src.rglob("*")):
        if src_file.is_dir():
            continue
        rel = src_file.relative_to(TEMPLATE_ROOT)
        dest_file = target / rel
        if force or not dest_file.exists():
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dest_file)
            created.append(str(rel))

    return created


def render_agents_md(profile: dict[str, Any]) -> str:
    fw_root = Path(profile["framework_root"])
    proj = profile["project"]
    enabled_packs: list[str] = profile["enabled_packs"]
    disabled_features: list[str] = profile["disabled_features"]
    pack_options: dict[str, Any] = profile["pack_options"]

    lines: list[str] = [
        f"# {proj['name']} — AI 协作总入口（AGENTS.md）",
        "",
        "> 本文件由 `ai-dev-framework/scripts/init-project.py` 根据 `project-profile.yaml` 生成，是 Cursor / Claude Code / Codex / Antigravity 四端共享的单一入口。",
        "",
        "## 1. 项目画像",
        f"- **项目名称**：{proj['name']}",
        f"- **项目类型**：`{proj['type']}`（`legacy` 必须先考古+锁现状行为再改动；`new` 先立薄版 `docs/domain/`）",
    ]
    if proj.get("backend_path"):
        lines.append(f"- **后端路径**：`{proj['backend_path']}`")
    if proj.get("frontend_path"):
        lines.append(f"- **前端路径**：`{proj['frontend_path']}`")

    lines.extend([
        "",
        "## 2. 必读内核与业务大脑（按需切片装载，禁止整库硬塞）",
        f"- **个人框架总纲**：`{fw_root / 'core/AGENTS-CORE.md'}`",
        f"- **S/M/L 分级路由**：`{fw_root / 'core/triage.md'}`",
        f"- **知识查证与反哺协议**：`{fw_root / 'core/knowledge-protocol.md'}`",
        f"- **人工 2+1 轻卡点模板**：`{fw_root / 'core/human-checkpoints.md'}`",
        "- **项目裁剪清单**：`project-profile.yaml`",
        "- **本项目活业务大脑**：`docs/domain/README.md`、`docs/domain/invariants.md`、`docs/adr/README.md`",
        "",
        "## 3. 五阶段工作流与独立评审角色",
        f"- 01 探索与 1 页决策简报：`{fw_root / 'core/workflows/01-discover-and-propose.md'}`",
        f"- 02 多方案设计与红队审计：`{fw_root / 'core/workflows/02-design-and-audit.md'}`",
        f"- 03 切片实施与 TDD：`{fw_root / 'core/workflows/03-plan-and-implement.md'}`",
        f"- 04 门禁验证与人话导览：`{fw_root / 'core/workflows/04-verify-and-walkthrough.md'}`",
        f"- 05 归档反哺与框架迭代：`{fw_root / 'core/workflows/05-archive-and-evolve.md'}`",
        f"- 只读评审角色：`{fw_root / 'core/reviewers/'}`（`design-red-team.md` / `code-and-security-reviewer.md` / `acceptance-verifier.md`）",
        "",
        "## 4. 本项目已启用的能力包（Packs）",
    ])

    if enabled_packs:
        for pack in enabled_packs:
            pack_rule = fw_root / "packs" / pack / "rules.md"
            opts = pack_options.get(pack, {})
            extra_parts = []
            if isinstance(opts, dict):
                if opts.get("docs_root"):
                    extra_parts.append(f"docs_root=`{opts['docs_root']}`")
                if opts.get("enabled_submodules"):
                    subs = ", ".join(f"`{s}`" for s in opts["enabled_submodules"])
                    extra_parts.append(f"仅启用子模块: {subs}")
                if opts.get("verify_script"):
                    extra_parts.append(f"门禁脚本=`{opts['verify_script']}`")
            extra_str = f"（{'；'.join(extra_parts)}）" if extra_parts else ""
            lines.append(f"- **`{pack}`**：`{pack_rule}`{extra_str}")
    else:
        lines.append("- _当前未启用额外技术栈 Pack，仅执行 `core/` 通用内核规则。_")

    lines.extend([
        "",
        "## 5. 显式禁用的能力与规范（严禁 AI 强行加载或检查）",
    ])
    if disabled_features:
        for item in disabled_features:
            lines.append(f"- {item}")
    else:
        lines.append("- 未在 `project-profile.yaml` 中启用的 Pack 及子模块一律不加载、不强检。")

    lines.extend([
        "",
        "## 6. 每次协作的硬纪律",
        "1. 接到任务先定 **S / M / L 分级**；M/L 级任务严禁跳过 **【卡点 1】1 页决策简报** 直接开写代码。",
        "2. 需求与设计阶段必须 **AI 主动查库、暴露边界冲突、给 ≥2 套方案对比与推荐**，交给人评审拍板。",
        "3. M/L 级交付后必须输出 **【卡点 2】实现导览与脆弱点报告**（含真实验证证据与 `docs/domain/` 增量草案）。",
        "",
    ])
    return "\n".join(lines)


def render_claude_md(project_name: str) -> str:
    return (
        f"# {project_name} (Claude Code 入口)\n\n"
        "请优先读取并严格遵循根目录的 `AGENTS.md` 与 `project-profile.yaml`。\n\n"
        "- 所有分级规则、工作流、已启用 Pack、禁用红线与活业务大脑索引均以 `AGENTS.md` 为单一事实源。\n"
        "- 遇到 M/L 级需求，先输出《1 页决策简报》等待人拍板，严禁跳过决策直接大改代码。\n"
    )


def render_cursor_mdc(project_name: str) -> str:
    return (
        "---\n"
        f'description: "{project_name} 统一 AI 研发框架薄入口（指向 AGENTS.md 与 project-profile.yaml）"\n'
        "alwaysApply: true\n"
        "---\n\n"
        f"# {project_name} AI 研发框架入口\n\n"
        "每次处理需求、设计、编码或排查前，请先读取根目录 `AGENTS.md` 与 `project-profile.yaml`：\n\n"
        "1. 严格遵守 `project-profile.yaml` 中声明的启用 Pack 与禁用项（未启用的规范不加载、不强检）。\n"
        "2. 先按 `core/triage.md` 判定 **S / M / L 分级**；M/L 级任务必须先提交《1 页决策简报》供人评审拍板。\n"
        "3. 交付 M/L 级改动后必须输出《实现导览与脆弱点报告》，并提炼 `docs/domain/` 活业务记忆增量更新。\n"
    )


def sync_adapters(target: Path, profile: dict[str, Any]) -> list[str]:
    updated: list[str] = []

    agents_path = target / "AGENTS.md"
    agents_path.write_text(render_agents_md(profile), encoding="utf-8")
    updated.append("AGENTS.md")

    claude_path = target / "CLAUDE.md"
    claude_path.write_text(render_claude_md(profile["project"]["name"]), encoding="utf-8")
    updated.append("CLAUDE.md")

    cursor_rule_path = target / ".cursor" / "rules" / "00-ai-framework.mdc"
    cursor_rule_path.parent.mkdir(parents=True, exist_ok=True)
    cursor_rule_path.write_text(render_cursor_mdc(profile["project"]["name"]), encoding="utf-8")
    updated.append(".cursor/rules/00-ai-framework.mdc")

    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化并同步 Personal AI-Dev Framework 到目标项目")
    parser.add_argument("--target", required=True, help="目标项目根目录路径")
    parser.add_argument("--name", help="项目名称（默认取目标目录名）")
    parser.add_argument("--type", choices=["new", "legacy"], default="legacy", help="项目类型：new 或 legacy")
    parser.add_argument(
        "--packs",
        default="",
        help=f"逗号分隔启用的 Pack 列表，可选：{', '.join(available_packs())}",
    )
    parser.add_argument("--sync", action="store_true", help="仅根据已有 project-profile.yaml 重新同步四端入口")
    parser.add_argument("--force", action="store_true", help="初始化时覆盖已存在的模板文件（谨慎使用）")

    args = parser.parse_args()
    target = Path(args.target).expanduser().resolve()

    if args.sync:
        profile_path = target / "project-profile.yaml"
        if not profile_path.exists():
            print(f"[ERROR] 未找到 {profile_path}，请先去掉 --sync 执行初始化。", file=sys.stderr)
            return 1
        profile = parse_profile(profile_path)
        updated = sync_adapters(target, profile)
        print(f"[OK] 已根据 project-profile.yaml 同步四端入口至 {target}:")
        for f in updated:
            print(f"  - {f}")
        return 0

    valid_packs = set(available_packs())
    chosen_packs = [p.strip() for p in args.packs.split(",") if p.strip()]
    unknown = [p for p in chosen_packs if p not in valid_packs]
    if unknown:
        print(f"[ERROR] 未知 Pack: {', '.join(unknown)}；可选: {', '.join(sorted(valid_packs))}", file=sys.stderr)
        return 1

    project_name = args.name or target.name
    created = copy_template_skeleton(target, project_name, args.type, chosen_packs, args.force)
    profile = parse_profile(target / "project-profile.yaml")
    updated = sync_adapters(target, profile)

    print(f"[OK] 已将 Personal AI-Dev Framework 接入项目: {target}")
    if created:
        print("新建模板文件:")
        for f in created:
            print(f"  + {f}")
    else:
        print("模板骨架已存在（未覆盖原有业务文档）。")
    print("已生成/更新四端入口:")
    for f in updated:
        print(f"  * {f}")
    print("\n下一步建议：")
    print(f"  1. 检查并裁剪 {target / 'project-profile.yaml'} 中的 enabled_submodules 与 disabled_features")
    print(f"  2. 如有修改，运行: python3 {Path(__file__).resolve()} --target \"{target}\" --sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
