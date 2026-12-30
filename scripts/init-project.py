#!/usr/bin/env python3
"""
Personal AI-Dev Framework v1.2 项目接入、NJA 文档按需裁剪同步与按工具编译脚本（零第三方依赖，仅用 Python 标准库）。

核心能力（v1.2）：
1. 工具四选一或任意多选（antigravity / claude / codex / cursor），互不混杂，不污染未选工具的目录。
2. 零运行时外链：将裁剪后的协作纪律、阶段工作流（含老项目冷启动建档 ai-dev-onboard）、前后端编码规范直接编译进目标项目原生目录。
3. NJA 底层文档按子模块裁剪同步：启用 nja-core 且配置 source_root 后，仅将已勾选子模块的 *-使用说明.md / 规范 / 前端公共组件文档同步到目标项目 docs/standards/nja/，彻底剔除 46M 指南、旧版冲突规则与未启用模块。
4. 业务本质与公共资产自动内联：同步时自动抽取 docs/domain/ 业务摘要内联进常驻入口，合并 docs/standards/ 公共组件/方法/Jar 至前后端编码规则。
5. 安全清理：取消某个工具、Pack 或 NJA 子模块后，--sync 自动清理带托管标记的过期文件，绝不误删业务代码与手工文档。
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Any


FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ROOT = FRAMEWORK_ROOT / "project-template"
CORE_ROOT = FRAMEWORK_ROOT / "core"
PACKS_ROOT = FRAMEWORK_ROOT / "packs"

VALID_TOOLS = ("antigravity", "claude", "codex", "cursor")
VALID_LAYOUTS = ("fullstack", "backend-only", "frontend-only", "multi-repo")

MANAGED_MARKER = "<!-- managed-by: personal-ai-dev-framework v1.2 (请勿直接手改，修改 project-profile.yaml / docs 后运行 --sync) -->"
MANAGED_DETECT_TOKEN = "managed-by: personal-ai-dev-framework"

NJA_BACKEND_DOC_MAP: dict[str, list[str]] = {
    "java-core": ["nja-saas-core-使用说明.md"],
    "java-base": ["nja-saas-core-base-使用说明.md"],
    "java-flow": ["nja-saas-core-flow-使用说明.md"],
    "java-todo": ["nja-saas-core-todo-使用说明.md"],
    "java-message": ["nja-saas-core-message-使用说明.md"],
    "java-fs": ["nja-saas-core-fs-使用说明.md"],
    "java-print": ["nja-saas-core-print-使用说明.md"],
    "java-security": ["nja-saas-core-security-使用说明.md"],
    "java-ai": [
        "nja-saas-ai-ocr-使用说明.md",
        "nja-saas-ai-field-extract-使用说明.md",
        "nja-saas-ai-mcp-使用说明.md",
    ],
    "java-pre-review": ["nja-saas-pre-review-使用说明.md"],
}

NJA_BACKEND_SUBMODULES = set(NJA_BACKEND_DOC_MAP.keys()) | {"liquibase"}
NJA_FRONTEND_SUBMODULES = {"vue2-ui", "vue2-weboffice"}

NJA_FRONTEND_CORE_FILES = [
    "README.md",
    "产品-通用组件.md",
    "产品-js使用说明.md",
    "业务组件应用清单.md",
    "front-aliases.md",
    "java-ui-crossref.md",
    "页面设计方案.md",
]


def available_packs() -> list[str]:
    if not PACKS_ROOT.exists():
        return []
    return sorted(
        p.name for p in PACKS_ROOT.iterdir()
        if p.is_dir() and (p / "pack.yaml").exists()
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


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
            "layout": "fullstack",
            "backend_path": "",
            "frontend_path": "",
        },
        "enabled_tools": [],
        "enabled_packs": [],
        "disabled_features": [],
        "pack_options": {},
    }

    lines = profile_path.read_text(encoding="utf-8").splitlines()
    section: str | None = None
    current_pack: str | None = None
    current_pack_list_key: str | None = None

    list_sections = ("enabled_tools", "enabled_packs", "disabled_features")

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
                elif key in ("project", "pack_options", *list_sections):
                    section = key
                    if val == "[]" and key in list_sections:
                        data[key] = []
                else:
                    section = None
            continue

        if section == "project" and indent >= 2 and ":" in stripped:
            key, val = stripped.split(":", 1)
            data["project"][key.strip()] = strip_comment_and_quotes(val)
        elif section in list_sections and stripped.startswith("- "):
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


def detect_layout_and_paths(
    target: Path,
    layout_arg: str | None,
    backend_arg: str | None,
    frontend_arg: str | None,
    chosen_packs: list[str],
) -> tuple[str, str, str]:
    """智能推导项目结构与前后端路径，支持前后端同仓、纯后端、纯前端和多仓。"""
    backend_path = backend_arg if backend_arg is not None else ""
    frontend_path = frontend_arg if frontend_arg is not None else ""

    if layout_arg:
        layout = layout_arg
    elif backend_path and frontend_path:
        layout = (
            "multi-repo"
            if (backend_path.startswith("..") or frontend_path.startswith("..") or Path(backend_path).is_absolute() or Path(frontend_path).is_absolute())
            else "fullstack"
        )
    elif backend_path:
        layout = "backend-only"
    elif frontend_path:
        layout = "frontend-only"
    else:
        detected_be = next((d for d in ("backend", "server", "api", "service") if (target / d).is_dir()), "")
        detected_fe = next((d for d in ("frontend", "web", "ui", "client", "app") if (target / d).is_dir()), "")
        if detected_be and detected_fe:
            layout, backend_path, frontend_path = "fullstack", detected_be, detected_fe
        elif chosen_packs and set(chosen_packs) <= {"springboot-mp", "verify-loop"} and "springboot-mp" in chosen_packs:
            layout, backend_path, frontend_path = "backend-only", ".", ""
        elif chosen_packs and set(chosen_packs) <= {"vue3-ep", "verify-loop"} and "vue3-ep" in chosen_packs:
            layout, backend_path, frontend_path = "frontend-only", "", "."
        else:
            layout = "fullstack"

    if layout == "backend-only" and not backend_path:
        backend_path = "."
    elif layout == "frontend-only" and not frontend_path:
        frontend_path = "."
    elif layout == "fullstack":
        if not backend_path:
            backend_path = next((d for d in ("backend", "server", "api") if (target / d).is_dir()), "backend")
        if not frontend_path:
            frontend_path = next((d for d in ("frontend", "web", "ui", "client") if (target / d).is_dir()), "frontend")

    return layout, backend_path, frontend_path


def copy_template_skeleton(
    target: Path,
    project_name: str,
    project_type: str,
    layout: str,
    backend_path: str,
    frontend_path: str,
    tools: list[str],
    packs: list[str],
    nja_source: str,
    force: bool,
) -> list[str]:
    created: list[str] = []
    target.mkdir(parents=True, exist_ok=True)

    profile_dest = target / "project-profile.yaml"
    if force or not profile_dest.exists():
        tpl = (TEMPLATE_ROOT / "project-profile.yaml").read_text(encoding="utf-8")
        tools_yaml = "\n".join(f"  - {t}" for t in tools)
        packs_yaml = "\n".join(f"  - {p}" for p in packs) if packs else "  # - springboot-mp"
        content = (
            tpl.replace("{{FRAMEWORK_ROOT}}", str(FRAMEWORK_ROOT))
            .replace("{{PROJECT_NAME}}", project_name)
            .replace("{{PROJECT_TYPE}}", project_type)
            .replace("{{PROJECT_LAYOUT}}", layout)
            .replace("{{BACKEND_PATH}}", backend_path)
            .replace("{{FRONTEND_PATH}}", frontend_path)
            .replace("{{ENABLED_TOOLS_YAML}}", tools_yaml)
            .replace("{{ENABLED_PACKS_YAML}}", packs_yaml)
            .replace("{{NJA_SOURCE_ROOT}}", nja_source)
        )
        profile_dest.write_text(content, encoding="utf-8")
        created.append(str(profile_dest.relative_to(target)))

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


def prune_empty_parents(path: Path, stop_at: Path) -> None:
    cur = path.parent
    stop_resolved = stop_at.resolve()
    while cur.resolve() != stop_resolved:
        try:
            if cur.exists() and not any(cur.iterdir()):
                cur.rmdir()
                cur = cur.parent
            else:
                break
        except OSError:
            break


def sync_nja_docs(target: Path, profile: dict[str, Any]) -> tuple[str, list[str], list[str], list[str]]:
    """
    若启用 nja-core 且配置了有效的 source_root（指向 nja-project-cursor-framework）：
    按 enabled_submodules 精确裁剪同步所需文档至目标项目 docs/standards/nja/，
    生成专属 INDEX.md 并维护托管清单，自动清理取消勾选的子模块文档。

    返回: (effective_docs_root, synced_rels, pruned_rels, notes)
    """
    nja_dest = target / "docs" / "standards" / "nja"
    manifest_path = nja_dest / ".managed-manifest"
    synced: list[str] = []
    pruned: list[str] = []
    notes: list[str] = []

    prev_manifest_files: set[Path] = set()
    if manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            rel = line.strip()
            if rel:
                prev_manifest_files.add((nja_dest / rel).resolve())

    # 若未启用 nja-core，则清理之前托管同步的 docs/standards/nja/
    if "nja-core" not in profile["enabled_packs"]:
        for old_file in sorted(prev_manifest_files):
            if old_file.is_file():
                pruned.append(str(old_file.relative_to(target.resolve())))
                old_file.unlink()
                prune_empty_parents(old_file, target)
        if manifest_path.exists():
            manifest_path.unlink()
            prune_empty_parents(manifest_path, target)
        return "", synced, pruned, notes

    nja_opts = profile["pack_options"].get("nja-core", {})
    raw_source = (nja_opts.get("source_root") or nja_opts.get("docs_root") or "").strip()
    enabled_subs = list(nja_opts.get("enabled_submodules", []))

    source_dir: Path | None = None
    if raw_source:
        cand = Path(raw_source).expanduser()
        if not cand.is_absolute():
            cand = (target / cand).resolve()
        else:
            cand = cand.resolve()
        if (cand / "docs" / "框架").is_dir():
            source_dir = cand

    # 场景 1：没有有效本地源仓库，但项目里已存在之前同步提交过的 docs/standards/nja/（如协作者拉仓场景）
    if source_dir is None:
        if (nja_dest / "INDEX.md").is_file():
            notes.append("未检测到本地 nja-core.source_root，继续使用项目内已同步的 `docs/standards/nja/`。")
            return "docs/standards/nja", synced, pruned, notes
        fallback = raw_source or "docs/standards/nja"
        if raw_source:
            notes.append(f"提示：未在 `{raw_source}` 找到 `docs/框架/`，未能自动同步 NJA 文档（请检查 `nja-core.source_root` 路径）。")
        else:
            notes.append("提示：如需自动将 NJA 架构文档裁剪同步进项目内 `docs/standards/nja/`，请在 `project-profile.yaml` 配置 `pack_options.nja-core.source_root`。")
        return fallback, synced, pruned, notes

    # 场景 2：检测到合法的 nja-project-cursor-framework 源仓库 → 按勾选子模块裁剪拷贝
    copy_plan: list[tuple[Path, Path, str]] = []  # (src, dest, category)
    fw_docs = source_dir / "docs" / "框架"
    spec_docs = source_dir / "docs" / "规范"

    enabled_be_java = [s for s in enabled_subs if s in NJA_BACKEND_DOC_MAP]
    if enabled_be_java:
        for spec_name in ("架构分层与代码风格.md", "后端规范.md"):
            src = spec_docs / spec_name
            if src.is_file():
                copy_plan.append((src, nja_dest / "backend" / spec_name, "backend-spec"))
        for sub in enabled_be_java:
            for fname in NJA_BACKEND_DOC_MAP[sub]:
                src = fw_docs / fname
                if src.is_file():
                    copy_plan.append((src, nja_dest / "backend" / fname, f"backend:{sub}"))

    if "vue2-ui" in enabled_subs:
        ui_spec = spec_docs / "前端UI规范.md"
        if ui_spec.is_file():
            copy_plan.append((ui_spec, nja_dest / "frontend" / "前端UI规范.md", "frontend-spec"))
        fe_src_root = fw_docs / "前端"
        if fe_src_root.is_dir():
            for fname in NJA_FRONTEND_CORE_FILES:
                src = fe_src_root / fname
                if src.is_file():
                    copy_plan.append((src, nja_dest / "frontend" / fname, "frontend:vue2-ui"))
            for subdir_name in ("components", "scenarios"):
                sub_src = fe_src_root / subdir_name
                if sub_src.is_dir():
                    for src in sorted(sub_src.rglob("*.md")):
                        rel_sub = src.relative_to(fe_src_root)
                        copy_plan.append((src, nja_dest / "frontend" / rel_sub, f"frontend:vue2-ui/{subdir_name}"))

    if "vue2-weboffice" in enabled_subs:
        wo_src = fw_docs / "前端" / "产品-webOffice使用说明.md"
        if wo_src.is_file():
            copy_plan.append((wo_src, nja_dest / "frontend" / "产品-webOffice使用说明.md", "frontend:vue2-weboffice"))

    # 执行拷贝并记录新托管清单
    new_manifest_rel: list[str] = []
    new_manifest_abs: set[Path] = set()
    be_index_rows: list[str] = []
    fe_index_rows: list[str] = []

    for src, dest, cat in copy_plan:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        rel_in_nja = str(dest.relative_to(nja_dest))
        new_manifest_rel.append(rel_in_nja)
        new_manifest_abs.add(dest.resolve())
        synced.append(str(dest.relative_to(target.resolve())))
        if cat.startswith("backend"):
            be_index_rows.append(f"- `{rel_in_nja}`（{cat}）")
        else:
            fe_index_rows.append(f"- `{rel_in_nja}`（{cat}）")

    # 生成裁剪后的项目内 INDEX.md
    index_lines = [
        MANAGED_MARKER,
        "",
        "# NJA 底层平台文档索引（本项目已裁剪版）",
        "",
        f"> 本目录由 `init-project.py --sync` 按 `project-profile.yaml` 的 `enabled_submodules` 裁剪同步生成（仅包含本项目实际启用的模块，不含 46M 指南与未启用模块）。",
        f"> 已启用子模块：{', '.join(f'`{s}`' for s in enabled_subs) if enabled_subs else '（无）'}",
        "",
    ]
    if be_index_rows:
        index_lines.append("## 后端文档（公共 Jar / 公共方法 / 代码规范）")
        index_lines.extend(be_index_rows)
        index_lines.append("")
    if fe_index_rows:
        index_lines.append("## 前端文档（Vue 2 公共组件 / UI 规范）")
        index_lines.extend(fe_index_rows)
        index_lines.append("")
    if not be_index_rows and not fe_index_rows:
        index_lines.append("_当前未勾选任何可同步的 NJA 文档子模块。_")
        index_lines.append("")

    nja_dest.mkdir(parents=True, exist_ok=True)
    index_path = nja_dest / "INDEX.md"
    index_path.write_text("\n".join(index_lines), encoding="utf-8")
    new_manifest_rel.append("INDEX.md")
    new_manifest_abs.add(index_path.resolve())
    synced.append(str(index_path.relative_to(target.resolve())))

    # 清理之前同步但现已取消勾选的 NJA 文档
    for old_file in sorted(prev_manifest_files - new_manifest_abs):
        if old_file.is_file():
            pruned.append(str(old_file.relative_to(target.resolve())))
            old_file.unlink()
            prune_empty_parents(old_file, target)

    manifest_path.write_text("\n".join(sorted(set(new_manifest_rel))) + "\n", encoding="utf-8")
    return "docs/standards/nja", synced, pruned, notes


def is_placeholder_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    markers = ("_示例", "_（待补充", "待补充：", "示例：")
    return any(m in s for m in markers)


def extract_domain_digest(target: Path, max_lines: int = 45) -> str:
    """从目标项目 docs/domain/ 抽取真实业务不变量与术语摘要，自动内联进常驻入口。"""
    domain_dir = target / "docs" / "domain"
    extracted: list[str] = []

    inv_path = domain_dir / "invariants.md"
    if inv_path.exists():
        inv_items = [
            line.strip()
            for line in inv_path.read_text(encoding="utf-8").splitlines()
            if line.strip().startswith("- ") and not is_placeholder_line(line)
        ]
        if inv_items:
            extracted.append("### 核心业务不变量与历史兼容红线（摘自 `docs/domain/invariants.md`）")
            extracted.extend(inv_items[:25])

    gloss_path = domain_dir / "glossary.md"
    if gloss_path.exists():
        gloss_rows = []
        for line in gloss_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s.startswith("|") or s.startswith("| 业务术语") or s.startswith("| :---"):
                continue
            if is_placeholder_line(s):
                continue
            gloss_rows.append(s)
        if gloss_rows:
            if extracted:
                extracted.append("")
            extracted.append("### 核心领域术语速览（摘自 `docs/domain/glossary.md`）")
            extracted.append("| 业务术语 | 精确含义 | 对应实体 / 表 / 模块 | 常见误解或区分点 |")
            extracted.append("| :--- | :--- | :--- | :--- |")
            extracted.extend(gloss_rows[:15])

    if not extracted:
        return (
            "> 当前 `docs/domain/` 尚未填充真实业务内容（**冷启动阶段**）。\n"
            "> 建议首次介入时先触发 **`ai-dev-onboard`（项目冷启动建档）**，由 AI 自动盘点公共 Jar/公共方法/公共组件与薄版业务骨架交给人确认，再运行 `--sync` 固化至此。"
        )

    if len(extracted) > max_lines:
        extracted = extracted[:max_lines] + ["", "> _（摘要已截断，完整内容请查阅 `docs/domain/`）_"]

    return "\n".join(extracted)


def extract_custom_standards(doc_path: Path) -> str:
    """读取项目自有 docs/standards/{backend,frontend}-common.md 中的真实有效内容（过滤纯示例行）。"""
    if not doc_path.exists():
        return ""
    raw_lines = doc_path.read_text(encoding="utf-8").splitlines()
    header_prefixes = ("| :---", "| 依赖", "| 类", "| 组件", "| 名称")
    meaningful_non_template = [
        l for l in raw_lines
        if (l.strip().startswith("- ") or (l.strip().startswith("|") and not l.strip().startswith(header_prefixes)))
        and not is_placeholder_line(l)
    ]
    if not meaningful_non_template:
        return ""
    body_lines = []
    for l in raw_lines:
        if l.startswith("# ") or l.startswith("> "):
            continue
        if is_placeholder_line(l) and (l.strip().startswith("- ") or l.strip().startswith("|")):
            continue
        body_lines.append(l)
    return "\n".join(body_lines).strip()


def has_backend_scope(profile: dict[str, Any], target: Path) -> bool:
    layout = profile["project"].get("layout", "fullstack")
    if layout == "frontend-only":
        return False
    packs = set(profile["enabled_packs"])
    nja_subs = set(profile["pack_options"].get("nja-core", {}).get("enabled_submodules", []))
    if "springboot-mp" in packs:
        return True
    if "nja-core" in packs and (not nja_subs or bool(nja_subs & NJA_BACKEND_SUBMODULES)):
        return True
    if profile["project"].get("backend_path"):
        return True
    if extract_custom_standards(target / "docs" / "standards" / "backend-common.md"):
        return True
    return False


def has_frontend_scope(profile: dict[str, Any], target: Path) -> bool:
    layout = profile["project"].get("layout", "fullstack")
    if layout == "backend-only":
        return False
    packs = set(profile["enabled_packs"])
    nja_subs = set(profile["pack_options"].get("nja-core", {}).get("enabled_submodules", []))
    if "vue3-ep" in packs:
        return True
    if "nja-core" in packs and bool(nja_subs & NJA_FRONTEND_SUBMODULES):
        return True
    if profile["project"].get("frontend_path"):
        return True
    if extract_custom_standards(target / "docs" / "standards" / "frontend-common.md"):
        return True
    return False


def build_globs(subpath: str, patterns: list[str]) -> list[str]:
    p = (subpath or "").strip().strip("/")
    if not p or p == "." or p.startswith("..") or Path(p).is_absolute():
        return patterns
    return [f"{p}/{pat}" for pat in patterns]


def is_in_repo_subdir(target: Path, rel_path: str) -> Path | None:
    p = (rel_path or "").strip().strip("/")
    if not p or p == "." or p.startswith("..") or Path(p).is_absolute():
        return None
    candidate = (target / p).resolve()
    try:
        candidate.relative_to(target.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_dir() else None


def render_backend_standards_body(profile: dict[str, Any], target: Path, nja_docs_root: str) -> str:
    packs = profile["enabled_packs"]
    pack_opts = profile["pack_options"]
    sections: list[str] = [
        f"# {profile['project']['name']} — 后端编码规范（公共方法 / 公共 Jar / 安全红线）",
        "",
        "> 编码阶段最高纪律：写后端代码前，**优先复用本项目已有的公共 Jar 依赖、公共工具方法与基础基类**，禁止重复造轮子或凭空假设未实现能力。",
        "",
    ]

    if "nja-core" in packs:
        nja_opts = pack_opts.get("nja-core", {})
        docs_root = nja_docs_root or "docs/standards/nja"
        enabled_subs = [s for s in nja_opts.get("enabled_submodules", []) if s in NJA_BACKEND_SUBMODULES]
        if not nja_opts.get("enabled_submodules") or enabled_subs:
            sub_str = ", ".join(f"`{s}`" for s in enabled_subs) if enabled_subs else "（请在 project-profile.yaml 中明确勾选）"
            sections.append("## 1. NJA 底层平台后端规范（已裁剪）")
            sections.append(f"- **项目内 NJA 文档索引**：`{docs_root}/INDEX.md`")
            sections.append(f"- **本项目仅启用后端子模块**：{sub_str}（未勾选模块严禁引入或检查）")
            sections.append("")
            sections.append(read_text(PACKS_ROOT / "nja-core" / "backend-rules.md").replace("<docs_root>", docs_root))
            sections.append("")

    if "springboot-mp" in packs:
        sections.append("## 2. Spring Boot + MyBatis-Plus 工程与安全规范")
        sections.append(read_text(PACKS_ROOT / "springboot-mp" / "rules.md"))
        sections.append("")

    custom_be = extract_custom_standards(target / "docs" / "standards" / "backend-common.md")
    sections.append("## 3. 本项目后端公共 Jar、公共方法与特殊约束")
    if custom_be:
        sections.append(custom_be)
    else:
        sections.append("- 请通过 `ai-dev-onboard` 冷启动建档或在 `docs/standards/backend-common.md` 登记本项目自有的公共 Jar、工具类与基类，并执行 `--sync` 自动内联至此。")
        sections.append("- 编写新工具类或引入新依赖前，务必先搜索项目 `pom.xml` / `build.gradle` 与 `common` 模块确认是否已有现成能力。")
    sections.append("")

    return "\n".join(sections).strip() + "\n"


def render_frontend_standards_body(profile: dict[str, Any], target: Path, nja_docs_root: str) -> str:
    packs = profile["enabled_packs"]
    pack_opts = profile["pack_options"]
    sections: list[str] = [
        f"# {profile['project']['name']} — 前端编码规范（公共组件 / 通用封装 / 安全红线）",
        "",
        "> 编码阶段最高纪律：写前端页面前，**优先复用架构和项目提供的公共组件、Composables/Hooks 与请求/字典封装**，禁止手写重复造轮子或从老页面拷贝排除项组件。",
        "",
    ]

    if "nja-core" in packs:
        nja_opts = pack_opts.get("nja-core", {})
        docs_root = nja_docs_root or "docs/standards/nja"
        enabled_subs = set(nja_opts.get("enabled_submodules", []))
        if "vue2-ui" in enabled_subs:
            sections.append("## 1. NJA 前端公共组件规范（vue2-ui 已启用）")
            sections.append(f"- **项目内 NJA 前端文档索引**：`{docs_root}/INDEX.md`、`{docs_root}/frontend/README.md`")
            sections.append("")
            sections.append(read_text(PACKS_ROOT / "nja-core" / "frontend-rules.md").replace("<docs_root>", docs_root))
            sections.append("")

    if "vue3-ep" in packs:
        sections.append("## 2. Vue 3 + Element Plus 前端工程规范")
        sections.append(read_text(PACKS_ROOT / "vue3-ep" / "rules.md"))
        sections.append("")

    custom_fe = extract_custom_standards(target / "docs" / "standards" / "frontend-common.md")
    sections.append("## 3. 本项目前端公共组件与通用封装")
    if custom_fe:
        sections.append(custom_fe)
    else:
        sections.append("- 请通过 `ai-dev-onboard` 冷启动建档或在 `docs/standards/frontend-common.md` 登记本项目自有的公共组件（表格/表单/弹窗/字典/请求封装），并执行 `--sync` 自动内联至此。")
        sections.append("- 新建组件前，务必先检索项目 `components/`、`composables/`、`utils/` 确认已有公共组件与方法。")
    sections.append("")

    return "\n".join(sections).strip() + "\n"


def render_core_body(
    profile: dict[str, Any],
    target: Path,
    tool_kind: str,
    local_nav_lines: list[str],
) -> str:
    proj = profile["project"]
    packs = profile["enabled_packs"]
    disabled = profile["disabled_features"]
    domain_digest = extract_domain_digest(target)

    lines: list[str] = [
        f"# {proj['name']} — AI 研发协作总纲（{tool_kind}）",
        "",
        "## 1. 项目画像",
        f"- **项目名称**：{proj['name']}",
        f"- **项目类型**：`{proj['type']}`（`legacy` 建议先完成一次冷启动建档 `ai-dev-onboard`，并在改老逻辑前先考古影响面 + 锁现状行为；`new` 先立薄版 `docs/domain/`）",
        f"- **仓库结构**：`{proj.get('layout', 'fullstack')}`",
    ]
    if proj.get("backend_path"):
        lines.append(f"- **后端目录**：`{proj['backend_path']}`")
    if proj.get("frontend_path"):
        lines.append(f"- **前端目录**：`{proj['frontend_path']}`")
    if packs:
        lines.append(f"- **已启用能力包**：{', '.join(f'`{p}`' for p in packs)}")
    else:
        lines.append("- **已启用能力包**：仅通用研发方法论内核（无额外技术栈 Pack）")

    lines.extend([
        "",
        "## 2. 活业务本质摘要（持续演进，先懂业务再给方案）",
        domain_digest,
        "",
        "- 完整业务资产目录：`docs/domain/`（词汇、不变量、主链路）、`docs/adr/`（决策账本）、`docs/features|changes|bugfixes/`、`docs/standards/`（公共组件/方法/Jar 及裁剪后的底层文档）。",
        "",
        "## 3. 人机分工与五条铁律",
        "- **角色翻转**：AI 是「调研员 + 方案设计师 + 工程师 + 自检员」，必须**主动先查代码库与业务文档**、暴露冲突与风险、给出 **≥2 套方案对比与推荐** 供人评审裁决；禁止把思考负担甩给人，也禁止不调研就盲目写代码。",
        "- **铁律 1（查证先于提问）**：代码库、`docs/domain/`、`docs/adr/` 与公共规范已能回答的问题直接采用并标出处；只把真正的权衡决策点抛给人。",
        "- **铁律 2（排除项硬红线）**：人明确说“本期不做 / 禁止引入”的内容，严禁顺手从模板或老代码带入，验收时须反向扫描。",
        "- **铁律 3（不变量不可侵犯）**：凡触及 `docs/domain/invariants.md` 或已有 ADR，未经人批准新 ADR 禁止擅自改写。",
        "- **铁律 4（验证与实现隔离）**：M/L 级任务的设计红队审计、代码安全审查与最终验收须采用**独立只读上下文**，禁止写代码者自审自批。",
        "- **铁律 5（禁止退化门禁）**：严禁删断言、过度 Mock 业务逻辑、加 `skipTests` / `@SuppressWarnings` / `eslint-disable` 伪造绿灯。",
        "- **文档权威顺序**：`当次拍板的决策简报/ADR` → `docs/domain/invariants.md` → `正式需求/OpenSpec` → `设计文档` → `原型/现有代码`。",
        "- 默认全部使用**简体中文**，直奔结论、权衡与风险。",
        "",
        "## 4. S / M / L 任务分级与 2+1 轻人工卡点",
        "接到任务后，**第一步必须给出 S / M / L 分级判定与一句话理由**：",
        "- **S 级（≤30 分钟，≤3 文件，无表结构/核心规则变更）**：快速查影响面 → 最小复现测试 → 修改验证 → 留 10 行精简记录。跳过重流程。",
        "- **M 级（常规单模块功能/迭代变更）**：AI 查库出 **【卡点 1】1 页决策简报**（停等拍板）→ 轻设计与 Given-When-Then 验收矩阵 → TDD 实现 + 独立代码安全审查 → 门禁实测 + 输出 **【卡点 2】实现导览与脆弱点报告** → 归档并更新 `docs/domain/`。",
        "- **L 级（复杂业务/架构变更/跨模块/高风险重构）**：深度反向访谈 + 决策简报 → 多方案设计 + ADR + 独立红队审计 → OpenSpec 提案切片 TDD → 全栈门禁 + 浏览器 E2E + 反敷衍验收 + 实现导览 → 归档反哺 + 阶段复盘卡。",
        "- **自动升级红线（命中即至少升一级）**：涉及表结构/存量迁移、认证/权限/审批/安全边界、业务不变量、或老项目疑似历史兼容分支。",
        "",
        "## 5. 显式禁用项（严禁加载或强检）",
    ])
    if disabled:
        for item in disabled:
            lines.append(f"- {item}")
    else:
        lines.append("- 未在 `project-profile.yaml` 启用的 Pack 与子模块一律不加载、不强检。")

    lines.extend([
        "",
        "## 6. 本项目已编译的阶段流程与编码规范（按需/自动触发）",
        *local_nav_lines,
        "",
    ])
    return "\n".join(lines)


def build_workflow_units(profile: dict[str, Any]) -> list[dict[str, str]]:
    """将冷启动建档 + 五阶段工作流 + 独立评审角色 + 卡点模板 + verify-loop 编译为 5 个项目内自包含单元。"""
    w00 = read_text(CORE_ROOT / "workflows" / "00-onboard-project.md")
    w01 = read_text(CORE_ROOT / "workflows" / "01-discover-and-propose.md")
    w02 = read_text(CORE_ROOT / "workflows" / "02-design-and-audit.md")
    w03 = read_text(CORE_ROOT / "workflows" / "03-plan-and-implement.md")
    w04 = read_text(CORE_ROOT / "workflows" / "04-verify-and-walkthrough.md")
    w05 = read_text(CORE_ROOT / "workflows" / "05-archive-and-evolve.md")
    r_red = read_text(CORE_ROOT / "reviewers" / "design-red-team.md")
    r_code = read_text(CORE_ROOT / "reviewers" / "code-and-security-reviewer.md")
    r_acc = read_text(CORE_ROOT / "reviewers" / "acceptance-verifier.md")
    checkpoints = read_text(CORE_ROOT / "human-checkpoints.md")

    cp_parts = checkpoints.split("\n## 卡点 2：")
    cp1_section = cp_parts[0]
    cp2_section = "## 卡点 2：" + cp_parts[1] if len(cp_parts) > 1 else checkpoints

    verify_extra = ""
    if "verify-loop" in profile["enabled_packs"]:
        v_script = profile["pack_options"].get("verify-loop", {}).get("verify_script", "")
        verify_extra = "\n\n---\n\n" + read_text(PACKS_ROOT / "verify-loop" / "rules.md")
        if v_script:
            verify_extra += f"\n\n- **本项目登记的一键门禁脚本**：`{v_script}`（交付前必须实际执行并附输出摘要）。"

    return [
        {
            "id": "ai-dev-onboard",
            "cursor_file": "30-workflow-onboard.mdc",
            "description": "老项目首次冷启动建档或重新盘点项目：扫描后端公共 Jar/公共方法、前端公共组件生成 docs/standards/，并提炼薄版 docs/domain/ 业务骨架供人纠偏确认。",
            "body": f"{w00}\n",
        },
        {
            "id": "ai-dev-discover",
            "cursor_file": "31-workflow-discover.mdc",
            "description": "需求分析、老项目考古、反向拷问、业务冲突排查与输出《1页决策简报》（开发前卡点1）。在接到新需求、改造需求或需要澄清方案时使用。",
            "body": f"{w01}\n\n---\n\n{cp1_section}\n",
        },
        {
            "id": "ai-dev-design-audit",
            "cursor_file": "32-workflow-design-audit.mdc",
            "description": "多方案架构/接口/数据设计、沉淀 ADR 与独立只读设计红队审计。在做技术方案设计、架构评审或设计自检时使用。",
            "body": f"{w02}\n\n---\n\n{r_red}\n",
        },
        {
            "id": "ai-dev-implement",
            "cursor_file": "33-workflow-implement.mdc",
            "description": "任务拆解、OpenSpec（L级）切片实施、TDD 测试先行与独立只读代码和安全审查。在开始编码实现、写单测或做代码审查时使用。",
            "body": f"{w03}\n\n---\n\n{r_code}\n",
        },
        {
            "id": "ai-dev-verify-archive",
            "cursor_file": "34-workflow-verify-archive.mdc",
            "description": "测试方案执行、六阶段门禁与浏览器 E2E 巡检、反敷衍验收、输出《实现导览与脆弱点报告》（卡点2）、增量归档与 docs/domain/ 业务记忆反哺复盘。",
            "body": f"{w04}{verify_extra}\n\n---\n\n{r_acc}\n\n---\n\n{w05}\n\n---\n\n{cp2_section}\n",
        },
    ]


def with_frontmatter_and_marker(frontmatter: str, body: str) -> str:
    return f"---\n{frontmatter.strip()}\n---\n\n{MANAGED_MARKER}\n\n{body.strip()}\n"


def with_marker(body: str) -> str:
    return f"{MANAGED_MARKER}\n\n{body.strip()}\n"


def collect_managed_files(target: Path) -> set[Path]:
    """扫描目标项目内带托管标记的历史生成文件（仅扫描框架可能写入的受控位置）。"""
    candidates: list[Path] = [
        target / "AGENTS.md",
        target / "CLAUDE.md",
    ]
    for pattern_dir in (
        target / ".cursor" / "rules",
        target / ".claude" / "rules",
        target / ".claude" / "skills",
        target / ".agents" / "skills",
    ):
        if pattern_dir.exists():
            candidates.extend(p for p in pattern_dir.rglob("*") if p.is_file())

    skip_dirs = {".git", "node_modules", "target", "dist", "build", ".venv", "__pycache__", ".idea"}
    base_depth = len(target.resolve().parts)
    for root, dirs, files in os.walk(target.resolve()):
        cur = Path(root)
        depth = len(cur.parts) - base_depth
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        if depth >= 4:
            dirs[:] = []
        if depth >= 1 and "AGENTS.md" in files:
            candidates.append(cur / "AGENTS.md")

    managed: set[Path] = set()
    for p in candidates:
        if not p.is_file():
            continue
        try:
            head = p.read_text(encoding="utf-8")[:512]
        except Exception:
            continue
        if MANAGED_DETECT_TOKEN in head:
            managed.add(p.resolve())
    return managed


def sync_adapters(target: Path, profile: dict[str, Any]) -> tuple[list[str], list[str], list[str], list[str], list[str]]:
    """
    先按需裁剪同步 NJA 文档（如启用 nja-core），再根据 enabled_tools 编译生成各工具专属原生文件，
    并安全清理已停用工具/子模块的托管文件。
    """
    tools = [t for t in profile["enabled_tools"] if t in VALID_TOOLS]
    if not tools:
        raise ValueError("project-profile.yaml 中未配置有效的 enabled_tools（请至少选择 antigravity / claude / codex / cursor 之一）。")

    nja_docs_root, nja_synced, nja_pruned, notes = sync_nja_docs(target, profile)

    previously_managed = collect_managed_files(target)
    written: dict[Path, str] = {}

    proj = profile["project"]
    be_enabled = has_backend_scope(profile, target)
    fe_enabled = has_frontend_scope(profile, target)

    be_body = render_backend_standards_body(profile, target, nja_docs_root) if be_enabled else ""
    fe_body = render_frontend_standards_body(profile, target, nja_docs_root) if fe_enabled else ""
    workflow_units = build_workflow_units(profile)

    be_globs = build_globs(
        proj.get("backend_path", ""),
        ["**/*.java", "**/pom.xml", "**/build.gradle*", "**/*Mapper.xml", "**/application*.yml", "**/application*.yaml", "**/application*.properties"],
    )
    fe_globs = build_globs(
        proj.get("frontend_path", ""),
        ["**/*.vue", "**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx", "**/package.json", "**/vite.config.*"],
    )

    # 1) Cursor 适配（完全独立在 .cursor/rules/）
    if "cursor" in tools:
        cursor_nav: list[str] = []
        if be_enabled:
            cursor_nav.append("- **后端编码规范（公共方法/Jar/安全）**：`.cursor/rules/10-backend-standards.mdc`（编辑后端代码时自动按路径触发）")
        if fe_enabled:
            cursor_nav.append("- **前端编码规范（公共组件/封装/安全）**：`.cursor/rules/20-frontend-standards.mdc`（编辑前端代码时自动按路径触发）")
        for wf in workflow_units:
            cursor_nav.append(f"- **阶段工作流 `{wf['id']}`**：`.cursor/rules/{wf['cursor_file']}`（{wf['description']}）")

        core_md = render_core_body(profile, target, "Cursor", cursor_nav)
        fm_core = (
            f'description: "{proj["name"]} 核心协作总纲、S/M/L分级、2+1卡点与活业务本质摘要"\n'
            "alwaysApply: true"
        )
        written[(target / ".cursor" / "rules" / "00-ai-core.mdc").resolve()] = with_frontmatter_and_marker(fm_core, core_md)

        if be_enabled:
            globs_str = ", ".join(be_globs)
            fm_be = (
                f'description: "{proj["name"]} 后端编码规范：公共 Jar 依赖、后端公共方法、分层与安全红线"\n'
                f"globs: {globs_str}\n"
                "alwaysApply: false"
            )
            written[(target / ".cursor" / "rules" / "10-backend-standards.mdc").resolve()] = with_frontmatter_and_marker(fm_be, be_body)

        if fe_enabled:
            globs_str = ", ".join(fe_globs)
            fm_fe = (
                f'description: "{proj["name"]} 前端编码规范：前端公共组件、通用封装、状态与安全红线"\n'
                f"globs: {globs_str}\n"
                "alwaysApply: false"
            )
            written[(target / ".cursor" / "rules" / "20-frontend-standards.mdc").resolve()] = with_frontmatter_and_marker(fm_fe, fe_body)

        for wf in workflow_units:
            fm_wf = (
                f'description: "{wf["description"]}"\n'
                "alwaysApply: false"
            )
            written[(target / ".cursor" / "rules" / wf["cursor_file"]).resolve()] = with_frontmatter_and_marker(fm_wf, wf["body"])

    # 2) Claude Code 适配（完全独立在 CLAUDE.md + .claude/rules/ + .claude/skills/）
    if "claude" in tools:
        claude_nav: list[str] = []
        if be_enabled:
            claude_nav.append("- **后端编码规范（公共方法/Jar/安全）**：`.claude/rules/backend-standards.md`（按 `paths` 自动触发）")
            paths_yaml = "\n".join(f'  - "{g}"' for g in be_globs)
            fm_be = f"paths:\n{paths_yaml}"
            written[(target / ".claude" / "rules" / "backend-standards.md").resolve()] = with_frontmatter_and_marker(fm_be, be_body)

        if fe_enabled:
            claude_nav.append("- **前端编码规范（公共组件/封装/安全）**：`.claude/rules/frontend-standards.md`（按 `paths` 自动触发）")
            paths_yaml = "\n".join(f'  - "{g}"' for g in fe_globs)
            fm_fe = f"paths:\n{paths_yaml}"
            written[(target / ".claude" / "rules" / "frontend-standards.md").resolve()] = with_frontmatter_and_marker(fm_fe, fe_body)

        for wf in workflow_units:
            claude_nav.append(f"- **阶段 Skill `{wf['id']}`**：`.claude/skills/{wf['id']}/SKILL.md`（{wf['description']}）")
            fm_sk = f"name: {wf['id']}\ndescription: {wf['description']}"
            written[(target / ".claude" / "skills" / wf["id"] / "SKILL.md").resolve()] = with_frontmatter_and_marker(fm_sk, wf["body"])

        core_md = render_core_body(profile, target, "Claude Code", claude_nav)
        written[(target / "CLAUDE.md").resolve()] = with_marker(core_md)

    # 3) Antigravity / Codex 适配（原生 AGENTS.md + .agents/skills/ + 同仓子目录级 AGENTS.md）
    agent_tools = [t for t in ("antigravity", "codex") if t in tools]
    if agent_tools:
        label = " / ".join("Antigravity" if t == "antigravity" else "Codex" for t in agent_tools)
        agent_nav: list[str] = []

        if be_enabled:
            be_subdir = is_in_repo_subdir(target, proj.get("backend_path", ""))
            if be_subdir is not None:
                rel_be = be_subdir.relative_to(target.resolve())
                written[(be_subdir / "AGENTS.md").resolve()] = with_marker(be_body)
                agent_nav.append(f"- **后端编码规范（公共方法/Jar/安全）**：`{rel_be / 'AGENTS.md'}`（进入后端目录自动生效）")
            else:
                be_sk_id = "ai-dev-backend-standards"
                fm_be_sk = (
                    f"name: {be_sk_id}\n"
                    f"description: {proj['name']} 后端编码规范：公共 Jar 依赖、后端公共方法、分层与安全红线。编写或审查后端代码前必读。"
                )
                written[(target / ".agents" / "skills" / be_sk_id / "SKILL.md").resolve()] = with_frontmatter_and_marker(fm_be_sk, be_body)
                agent_nav.append(f"- **后端编码规范（公共方法/Jar/安全）**：`.agents/skills/{be_sk_id}/SKILL.md`（编码前按需加载）")
                if proj.get("layout") == "fullstack" and proj.get("backend_path"):
                    notes.append(f"提示：后端子目录 `{proj['backend_path']}` 尚不存在，已暂生成为 `.agents/skills/{be_sk_id}/SKILL.md`；建好目录后运行 `--sync` 将自动升级为 `{proj['backend_path']}/AGENTS.md`。")

        if fe_enabled:
            fe_subdir = is_in_repo_subdir(target, proj.get("frontend_path", ""))
            if fe_subdir is not None:
                rel_fe = fe_subdir.relative_to(target.resolve())
                written[(fe_subdir / "AGENTS.md").resolve()] = with_marker(fe_body)
                agent_nav.append(f"- **前端编码规范（公共组件/封装/安全）**：`{rel_fe / 'AGENTS.md'}`（进入前端目录自动生效）")
            else:
                fe_sk_id = "ai-dev-frontend-standards"
                fm_fe_sk = (
                    f"name: {fe_sk_id}\n"
                    f"description: {proj['name']} 前端编码规范：前端公共组件、通用封装、状态与安全红线。编写或审查前端页面前必读。"
                )
                written[(target / ".agents" / "skills" / fe_sk_id / "SKILL.md").resolve()] = with_frontmatter_and_marker(fm_fe_sk, fe_body)
                agent_nav.append(f"- **前端编码规范（公共组件/封装/安全）**：`.agents/skills/{fe_sk_id}/SKILL.md`（编码前按需加载）")
                if proj.get("layout") == "fullstack" and proj.get("frontend_path"):
                    notes.append(f"提示：前端子目录 `{proj['frontend_path']}` 尚不存在，已暂生成为 `.agents/skills/{fe_sk_id}/SKILL.md`；建好目录后运行 `--sync` 将自动升级为 `{proj['frontend_path']}/AGENTS.md`。")

        for wf in workflow_units:
            agent_nav.append(f"- **阶段 Skill `{wf['id']}`**：`.agents/skills/{wf['id']}/SKILL.md`（{wf['description']}）")
            fm_sk = f"name: {wf['id']}\ndescription: {wf['description']}"
            written[(target / ".agents" / "skills" / wf["id"] / "SKILL.md").resolve()] = with_frontmatter_and_marker(fm_sk, wf["body"])

        core_md = render_core_body(profile, target, label, agent_nav)
        written[(target / "AGENTS.md").resolve()] = with_marker(core_md)

    updated_rels: list[str] = []
    for dest, content in sorted(written.items()):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        updated_rels.append(str(dest.relative_to(target.resolve())))

    pruned_rels: list[str] = []
    stale_files = sorted(previously_managed - set(written.keys()))
    for stale in stale_files:
        try:
            rel = str(stale.relative_to(target.resolve()))
            stale.unlink()
            prune_empty_parents(stale, target)
            pruned_rels.append(rel)
        except OSError:
            pass

    return updated_rels, pruned_rels, nja_synced, nja_pruned, notes


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Personal AI-Dev Framework v1.2：按所选 AI 工具编译规则并按需裁剪同步 NJA 架构文档进目标项目"
    )
    parser.add_argument("--target", required=True, help="目标项目根目录路径")
    parser.add_argument("--name", help="项目名称（默认取目标目录名）")
    parser.add_argument("--type", choices=["new", "legacy"], default="legacy", help="项目类型：new 或 legacy")
    parser.add_argument(
        "--layout",
        choices=list(VALID_LAYOUTS),
        default=None,
        help="仓库结构：fullstack（前后端同仓）| backend-only | frontend-only | multi-repo（省略时自动探测）",
    )
    parser.add_argument("--backend-path", default=None, help="后端路径（同仓示例 backend，纯后端 .）")
    parser.add_argument("--frontend-path", default=None, help="前端路径（同仓示例 frontend，纯前端 .）")
    parser.add_argument(
        "--tools",
        default="",
        help=f"必填（初始化时）：逗号分隔启用的 AI 工具，四选一或选多：{', '.join(VALID_TOOLS)}",
    )
    parser.add_argument(
        "--packs",
        default="",
        help=f"逗号分隔启用的 Pack 列表，可选：{', '.join(available_packs())}",
    )
    parser.add_argument(
        "--nja-source",
        default="",
        help="可选：本机 nja-project-cursor-framework 源仓库路径，启用 nja-core 时自动裁剪同步勾选模块文档至 docs/standards/nja/",
    )
    parser.add_argument("--sync", action="store_true", help="根据已有 project-profile.yaml 与 docs/ 重新编译同步规则（自动清理停用文件）")
    parser.add_argument("--force", action="store_true", help="初始化时覆盖已存在的模板文件（谨慎使用）")

    args = parser.parse_args()
    target = Path(args.target).expanduser().resolve()

    if args.sync:
        profile_path = target / "project-profile.yaml"
        if not profile_path.exists():
            print(f"[ERROR] 未找到 {profile_path}，请先去掉 --sync 执行初始化。", file=sys.stderr)
            return 1
        profile = parse_profile(profile_path)
        if args.tools:
            chosen_tools = [t.strip().lower() for t in args.tools.split(",") if t.strip()]
            unknown_t = [t for t in chosen_tools if t not in VALID_TOOLS]
            if unknown_t:
                print(f"[ERROR] 未知工具: {', '.join(unknown_t)}；可选: {', '.join(VALID_TOOLS)}", file=sys.stderr)
                return 1
            profile["enabled_tools"] = chosen_tools
        if args.nja_source:
            profile["pack_options"].setdefault("nja-core", {})["source_root"] = args.nja_source
        try:
            updated, pruned, nja_synced, nja_pruned, notes = sync_adapters(target, profile)
        except ValueError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        print(f"[OK] 已编译同步至 {target}（启用工具: {', '.join(profile['enabled_tools'])}）:")
        for f in updated:
            print(f"  * {f}")
        if nja_synced:
            print(f"已裁剪同步 NJA 文档至 docs/standards/nja/（共 {len(nja_synced)} 个文件）")
        if pruned or nja_pruned:
            print("已自动清理停用工具/子模块的旧托管文件:")
            for f in [*pruned, *nja_pruned]:
                print(f"  - {f}")
        for note in notes:
            print(f"  ! {note}")
        return 0

    chosen_tools = [t.strip().lower() for t in args.tools.split(",") if t.strip()]
    if not chosen_tools:
        print(
            f"[ERROR] 请通过 --tools 明确选择本项目使用的 AI 工具（四选一或任意多选）：{', '.join(VALID_TOOLS)}\n"
            f"  示例：--tools cursor  或  --tools antigravity,claude",
            file=sys.stderr,
        )
        return 1
    unknown_tools = [t for t in chosen_tools if t not in VALID_TOOLS]
    if unknown_tools:
        print(f"[ERROR] 未知工具: {', '.join(unknown_tools)}；可选: {', '.join(VALID_TOOLS)}", file=sys.stderr)
        return 1
    chosen_tools = list(dict.fromkeys(chosen_tools))

    valid_packs = set(available_packs())
    chosen_packs = [p.strip() for p in args.packs.split(",") if p.strip()]
    unknown_packs = [p for p in chosen_packs if p not in valid_packs]
    if unknown_packs:
        print(f"[ERROR] 未知 Pack: {', '.join(unknown_packs)}；可选: {', '.join(sorted(valid_packs))}", file=sys.stderr)
        return 1

    layout, backend_path, frontend_path = detect_layout_and_paths(
        target, args.layout, args.backend_path, args.frontend_path, chosen_packs
    )
    project_name = args.name or target.name
    created = copy_template_skeleton(
        target, project_name, args.type, layout, backend_path, frontend_path, chosen_tools, chosen_packs, args.nja_source, args.force
    )
    profile = parse_profile(target / "project-profile.yaml")
    updated, pruned, nja_synced, nja_pruned, notes = sync_adapters(target, profile)

    print(f"[OK] 已将 Personal AI-Dev Framework v1.2 接入项目: {target}")
    print(f"     布局: {layout} | 后端: {backend_path or '(无)'} | 前端: {frontend_path or '(无)'} | 工具: {', '.join(chosen_tools)}")
    if created:
        print("新建骨架文档:")
        for f in created:
            print(f"  + {f}")
    else:
        print("模板骨架已存在（未覆盖原有业务文档）。")
    print("已编译生成工具原生规范:")
    for f in updated:
        print(f"  * {f}")
    if nja_synced:
        print(f"已按勾选子模块裁剪同步 NJA 文档至 docs/standards/nja/（共 {len(nja_synced)} 个文件）")
    if pruned or nja_pruned:
        print("已清理旧托管文件:")
        for f in [*pruned, *nja_pruned]:
            print(f"  - {f}")
    for note in notes:
        print(f"  ! {note}")
    print("\n下一步建议：")
    if args.type == "legacy":
        print("  1. 在目标项目中让 AI 执行一次 `ai-dev-onboard`（老项目冷启动建档），自动盘点公共 Jar/公共方法/公共组件与薄版业务大脑")
        print(f"  2. 核对 {target / 'project-profile.yaml'} 中的 enabled_submodules / disabled_features，确认后运行 --sync 固化")
    else:
        print(f"  1. 在 {target / 'docs/standards/'} 登记本项目前端公共组件、后端公共方法与公共 Jar，并填薄版 docs/domain/")
        print(f"  2. 检查并裁剪 {target / 'project-profile.yaml'} 中的 enabled_tools / enabled_submodules / disabled_features")
    print(f"  3. 同步命令: python3 {Path(__file__).resolve()} --target \"{target}\" --sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
