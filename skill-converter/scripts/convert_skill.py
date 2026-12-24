#!/usr/bin/env python3
"""Convert Agent Skills between Claude and OpenCode layouts.

Handles Claude `.skill`/`.zip` packages, skill directories, and OpenCode flat
`.md` skills. Mechanical conversion only: extracts safely, normalizes
frontmatter, rewrites known environment paths, copies resources, validates,
and can package a portable Claude `.skill` archive. Body prose still needs the
manual semantic pass described in skill-converter's SKILL.md.

Usage:
  python3 convert_skill.py INPUT --to opencode --out .opencode/skills
  python3 convert_skill.py INPUT --to claude [--claude-variant portable|code] \
      --out .claude/skills [--package]
  python3 convert_skill.py OUTPUT_DIR --to opencode --check

Requires PyYAML (python3 -m pip install pyyaml).
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("convert_skill.py requires PyYAML: python3 -m pip install pyyaml")

SPEC_KEYS = (
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
)
CLAUDE_CODE_EXTRA = (
    "when_to_use",
    "argument-hint",
    "arguments",
    "disable-model-invocation",
    "user-invocable",
    "disallowed-tools",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "hooks",
    "paths",
    "shell",
)
CLAUDE_PORTABLE_KEYS = set(SPEC_KEYS)
CLAUDE_CODE_KEYS = set(SPEC_KEYS) | set(CLAUDE_CODE_EXTRA)
OPENCODE_KEYS = set(SPEC_KEYS) | {"disable-model-invocation"}

JUNK_NAMES = {
    ".git",
    ".svn",
    ".hg",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".DS_Store",
    "Thumbs.db",
    "node_modules",
    ".package-version",
}
JUNK_SUFFIXES = (".pyc", ".pyo")
SKILL_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ConversionError(Exception):
    pass


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    if len(value) > 64:
        value = value[:64].rstrip("-")
    return value or "skill"


def split_frontmatter(text: str):
    if text.startswith("\ufeff"):
        text = text[1:]
    m = re.match(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not m:
        return {}, text, False
    try:
        data = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        raise ConversionError(f"SKILL.md frontmatter is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConversionError("SKILL.md frontmatter must be a YAML mapping")
    return data, text[m.end():], True


def dump_skill(frontmatter: dict, body: str) -> str:
    dumped = yaml.safe_dump(
        frontmatter,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100000,
    )
    return "---\n" + dumped + "---\n\n" + body.lstrip("\r\n")


def safe_extract_zip(zip_path: Path, dest: Path):
    try:
        with zipfile.ZipFile(zip_path) as zf:
            for info in zf.infolist():
                name = info.filename
                p = Path(name)
                if p.is_absolute() or any(part == ".." for part in p.parts):
                    raise ConversionError(f"unsafe path in archive: {name!r}")
                mode = (info.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    raise ConversionError(f"symlink in archive is not allowed: {name!r}")
            zf.extractall(dest)
    except zipfile.BadZipFile as exc:
        raise ConversionError(f"not a valid zip/.skill archive: {zip_path}") from exc


def locate_skill_root(base: Path) -> Path:
    if (base / "SKILL.md").is_file():
        return base
    children = [
        p
        for p in base.iterdir()
        if p.is_dir() and p.name not in {"__MACOSX"} and not p.name.startswith(".")
    ]
    skill_children = [p for p in children if (p / "SKILL.md").is_file()]
    if len(skill_children) == 1:
        return skill_children[0]
    raise ConversionError(
        f"could not find SKILL.md at root or in a single top-level folder under {base}"
    )


def is_junk(part: str) -> bool:
    return part in JUNK_NAMES or part.endswith(JUNK_SUFFIXES)


def copy_skill_files(src_root: Path, dst_root: Path, warnings: list[str]):
    for path in sorted(src_root.rglob("*")):
        rel = path.relative_to(src_root)
        if any(is_junk(part) for part in rel.parts):
            continue
        target = dst_root / rel
        if path.is_symlink():
            warnings.append(f"skipped symlink in skill tree: {rel}")
            continue
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        if path.parent.name == "scripts" or path.name.endswith(".sh"):
            try:
                mode = target.stat().st_mode
                target.chmod(mode | 0o111)
            except OSError:
                pass
        else:
            try:
                if target.read_bytes()[:2] == b"#!":
                    target.chmod(target.stat().st_mode | 0o111)
            except OSError:
                pass


def normalize_metadata(value, warnings: list[str], where: str):
    if not isinstance(value, dict):
        warnings.append(f"{where}: metadata is not a mapping; dropped")
        return None
    out = {}
    for k, v in value.items():
        if isinstance(v, (dict, list, tuple)):
            warnings.append(f"{where}: metadata.{k} is not a scalar string; kept as-is, check validator")
            out[str(k)] = v
        elif not isinstance(v, str):
            out[str(k)] = str(v)
        else:
            out[str(k)] = v
    return out or None


def transform_to_opencode(fm: dict, skill_id: str, warnings: list[str], changes: list[str]):
    out = {}
    name = fm.get("name")
    if name is None:
        out["name"] = skill_id
        changes.append(f"name: set to directory id {skill_id!r}")
    else:
        out["name"] = str(name)

    description = fm.get("description")
    when_to_use = fm.get("when_to_use")
    if description is None and when_to_use is not None:
        description = str(when_to_use)
        warnings.append("description missing; used when_to_use as OpenCode description")
    elif description is not None and when_to_use is not None:
        merged = (str(description).rstrip() + " " + str(when_to_use).strip()).strip()
        if len(merged) <= 1024:
            description = merged
            changes.append("merged when_to_use into description")
        else:
            warnings.append(
                "when_to_use was dropped: merged description would exceed 1024 characters; merge it manually"
            )
    if description is None:
        warnings.append("description missing: OpenCode will not advertise this skill to the model")
    else:
        out["description"] = str(description)

    for key in ("license", "compatibility", "allowed-tools"):
        if key in fm:
            out[key] = fm[key]
    if "allowed-tools" in fm:
        warnings.append(
            "allowed-tools kept but OpenCode does not enforce it in SKILL.md; use opencode.json skill permissions if needed"
        )
    if "metadata" in fm:
        meta = normalize_metadata(fm["metadata"], warnings, "to opencode")
        if meta is not None:
            out["metadata"] = meta
    if "disable-model-invocation" in fm:
        out["disable-model-invocation"] = fm["disable-model-invocation"]

    handled = set(out) | {"when_to_use", "description", "metadata", "name", "allowed-tools"}
    for key in fm:
        if key in handled:
            continue
        if key in CLAUDE_CODE_EXTRA:
            warnings.append(
                f"Claude Code frontmatter field '{key}' has no OpenCode equivalent; removed — adapt manually if it matters"
            )
        else:
            warnings.append(f"unknown frontmatter field '{key}' removed for portability")
    return out


def transform_to_claude(
    fm: dict,
    source_id: str,
    requested_name: str | None,
    variant: str,
    warnings: list[str],
    changes: list[str],
):
    raw_name = requested_name or fm.get("name") or source_id
    name = slugify(str(raw_name))
    if str(raw_name) != name:
        changes.append(f"name: normalized {raw_name!r} -> {name!r} (required for Claude/Agent Skills)")
    if len(str(raw_name).strip()) > 64 and str(raw_name).strip() != name:
        warnings.append("name was longer than 64 characters; truncated")
    if requested_name and requested_name != name:
        warnings.append(f"--name {requested_name!r} is not kebab-case; using {name!r}")

    description = fm.get("description")
    if description is None or not str(description).strip():
        raise ConversionError("Claude skills require a non-empty description; add one to SKILL.md first")
    description = str(description).strip()
    if len(description) > 1024:
        raise ConversionError(
            f"description is {len(description)} characters; Claude/Agent Skills max is 1024. Shorten it first."
        )

    out = {"name": name, "description": description}
    for key in ("license", "compatibility"):
        if key in fm:
            value = fm[key]
            if key == "compatibility" and len(str(value)) > 500:
                raise ConversionError("compatibility exceeds Claude/Agent Skills max of 500 characters")
            out[key] = value
    if "allowed-tools" in fm:
        out["allowed-tools"] = fm["allowed-tools"]

    metadata = None
    if "metadata" in fm:
        metadata = normalize_metadata(dict(fm["metadata"]) if isinstance(fm["metadata"], dict) else fm["metadata"], warnings, "to claude")
    # Map OpenCode autoinvoke metadata to Claude Code's disable-model-invocation.
    if isinstance(metadata, dict) and "opencode/autoinvoke" in metadata:
        auto = metadata.pop("opencode/autoinvoke")
        hidden = auto is False or str(auto).strip().lower() in {"false", "0", "no", "off"}
        if hidden:
            if variant == "code":
                out.setdefault("disable-model-invocation", True)
                changes.append("metadata.opencode/autoinvoke false -> disable-model-invocation: true")
            else:
                warnings.append(
                    "metadata.opencode/autoinvoke dropped: portable .skill packages cannot enforce invocation control; use --claude-variant code for Claude Code"
                )
        else:
            changes.append("removed metadata.opencode/autoinvoke (true/default needs no setting)")
        if not metadata:
            metadata = None
    if metadata:
        out["metadata"] = metadata
    elif "metadata" in out:
        del out["metadata"]

    if variant == "code":
        for key in CLAUDE_CODE_EXTRA:
            if key in fm and key not in out:
                out[key] = fm[key]
        for key in fm:
            if key in CLAUDE_CODE_KEYS or key in {"description", "metadata"}:
                continue
            if key in {"allowed-tools", "license", "compatibility"}:
                continue
            warnings.append(f"frontmatter field '{key}' is not a Claude Code skill field; removed")
    else:
        for key in fm:
            if key in CLAUDE_PORTABLE_KEYS or key in {"description", "metadata"}:
                continue
            if key in CLAUDE_CODE_EXTRA:
                warnings.append(
                    f"Claude Code field '{key}' removed: portable .skill/Agent Skills packages accept only {', '.join(SPEC_KEYS)}"
                )
            else:
                warnings.append(f"frontmatter field '{key}' is not in the Agent Skills spec; removed")
    return out, name


def add_opencode_base_note(body: str, skill_id: str, changes: list[str]) -> str:
    if re.search(r"base director", body, re.I):
        return body
    if not re.search(r"<skill>|(?:scripts|references|assets)/", body):
        return body
    note = (
        "**Where commands run:** `<skill>` below means this skill's base directory — the directory "
        "containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project "
        f"install it is `.opencode/skills/{skill_id}/`, and for a global install "
        f"`~/.config/opencode/skills/{skill_id}/`). Use that base directory for bundled scripts "
        "and reference files; save working files in the current project directory."
    )
    m = re.search(r"^# .*$", body, re.M)
    if m:
        insert_at = m.end()
        body = body[:insert_at] + "\n\n" + note + body[insert_at:]
    else:
        body = note + "\n" + body
    changes.append("added OpenCode base-directory note")
    return body


def warn_matches(body: str, pattern: str, label: str, warnings: list[str]):
    for lineno, line in enumerate(body.splitlines(), 1):
        if re.search(pattern, line):
            warnings.append(f"SKILL.md line {lineno}: {label}: {line.strip()[:140]}")


def rewrite_body_to_opencode(body: str, skill_id: str, warnings: list[str], changes: list[str]):
    substs = [
        (r"\$\{CLAUDE_SKILL_DIR\}", "<skill>", "rewrote ${CLAUDE_SKILL_DIR} as <skill>"),
        (r"\$CLAUDE_SKILL_DIR\b", "<skill>", "rewrote $CLAUDE_SKILL_DIR as <skill>"),
        (r"\$\{CLAUDE_PROJECT_DIR\}", ".", "rewrote ${CLAUDE_PROJECT_DIR} as ."),
        (r"/mnt/user-data/outputs", "outputs", "rewrote /mnt/user-data/outputs as outputs"),
        (r"/mnt/user-data/uploads", "inputs", "rewrote /mnt/user-data/uploads as inputs"),
        (r"(?<![\w.-])python(?=\s)", "python3", "rewrote python command as python3"),
    ]
    total = 0
    for pattern, repl, message in substs:
        body, n = re.subn(pattern, repl, body)
        if n:
            changes.append(f"{message} ({n}x)")
            total += n
    # Make bundled-resource references resolve from the skill base directory.
    body, n = re.subn(
        r"(?<![\w./<>-])((?:scripts|references|assets)/[A-Za-z0-9_][A-Za-z0-9_./-]*)",
        r"<skill>/\1",
        body,
    )
    if n:
        changes.append(f"prefixed {n} bundled resource path(s) with <skill>/")
    body = add_opencode_base_note(body, skill_id, changes)

    warn_matches(body, r"!\s*`[^`]+`", "Claude Code dynamic command injection has no OpenCode equivalent; rewrite as an explicit step", warnings)
    warn_matches(body, r"^\s*```!", "Claude Code dynamic command block has no OpenCode equivalent; rewrite as an explicit step", warnings)
    warn_matches(body, r"\$ARGUMENTS\b|\$\{[0-9]+\}|\$[0-9]+\b", "Claude argument substitution has no OpenCode skill equivalent; rewrite in plain words", warnings)
    warn_matches(body, r"CLAUDE_PLUGIN_ROOT|/mnt/skills\b|/mnt/user-data\b", "remaining Claude-specific path; rewrite for OpenCode", warnings)
    warn_matches(body, r"\b(AskUserQuestion|present_files|SendUserFile|TodoWrite|WebFetch|WebSearch|Task)\b", "Claude Code tool name may not exist in OpenCode; make wording tool-agnostic", warnings)
    warn_matches(body, r"CLAUDE\.md\b", "check whether this should reference AGENTS.md / project instructions", warnings)
    return body


def rewrite_body_to_claude(
    body: str,
    variant: str,
    warnings: list[str],
    changes: list[str],
):
    if variant == "code":
        body, n = re.subn(r"<skill>/", "${CLAUDE_SKILL_DIR}/", body)
        if n:
            changes.append(f"rewrote <skill>/ as ${{CLAUDE_SKILL_DIR}}/ ({n}x)")
        body, n = re.subn(r"<skill>", "${CLAUDE_SKILL_DIR}", body)
        if n:
            changes.append(f"rewrote remaining <skill> as ${{CLAUDE_SKILL_DIR}} ({n}x)")
    else:
        body, n = re.subn(r"<skill>/", "", body)
        if n:
            changes.append(f"rewrote <skill>/ as skill-root-relative path ({n}x)")
        body, n = re.subn(r"<skill>", "the skill root directory", body)
        if n:
            changes.append(f"rewrote <skill> as prose ({n}x)")

    substs = [
        (r"~/.config/opencode/skills", "~/.claude/skills", "rewrote global OpenCode skills path as ~/.claude/skills"),
        (r"\.opencode/skills", ".claude/skills", "rewrote .opencode/skills as .claude/skills"),
        (r"opencode/autoinvoke", "CLAUDE-only metadata", "replaced opencode/autoinvoke mention"),
        (
            r"OpenCode reports it when loading the skill",
            "Claude Code reports it when loading the skill" if variant == "code" else "the skill folder is the base directory",
            "rewrote OpenCode base-directory wording",
        ),
    ]
    for pattern, repl, message in substs:
        body, n = re.subn(pattern, repl, body)
        if n:
            changes.append(f"{message} ({n}x)")

    warn_matches(body, r"opencode\.json|OpenCode|opencode(?![-/\w])", "OpenCode-specific text remains; check whether it should be Claude wording", warnings)
    warn_matches(body, r"skill://|\bskill tool\b|(?<![\w.-])@[a-z][a-z0-9-]*\b", "OpenCode invocation/config reference remains; adapt to Claude wording", warnings)
    warn_matches(body, r"<skill>", "OpenCode <skill> placeholder remains; adapt for Claude", warnings)
    if variant == "portable":
        warn_matches(body, r"\$\{CLAUDE_SKILL_DIR\}", "Claude Code-only path variable in portable .skill; use skill-root-relative paths", warnings)
    return body


def check_file_refs(body: str, root: Path, warnings: list[str]):
    pattern = re.compile(
        r"(?<![\w./-])(?:<skill>/|\$\{CLAUDE_SKILL_DIR\}/|\./)?"
        r"((?:scripts|references|assets)/[A-Za-z0-9_][A-Za-z0-9_./-]*)"
    )
    seen = set()
    for m in pattern.finditer(body):
        rel = m.group(1).rstrip(".,;:/")
        if not rel or rel in seen or "..." in rel:
            continue
        seen.add(rel)
        if not (root / rel).exists():
            warnings.append(f"referenced bundled file not found: {rel}")


def validate_skill(root: Path, target: str, claude_variant: str = "portable"):
    errors: list[str] = []
    warnings: list[str] = []
    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        return [f"missing {skill_md}"], warnings
    text = skill_md.read_text(encoding="utf-8")
    try:
        fm, body, has_fm = split_frontmatter(text)
    except ConversionError as exc:
        return [str(exc)], warnings
    if not has_fm:
        warnings.append("no YAML frontmatter found")
    name = fm.get("name")
    description = fm.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append("frontmatter description is required and must be non-empty")
    elif len(description) > 1024:
        (errors if target == "claude" else warnings).append(
            f"description is {len(description)} characters (Agent Skills max 1024)"
        )
    if "compatibility" in fm and len(str(fm["compatibility"])) > 500:
        (errors if target == "claude" else warnings).append("compatibility exceeds 500 characters")
    if "metadata" in fm and not isinstance(fm["metadata"], dict):
        errors.append("metadata must be a YAML mapping")

    if target == "claude":
        valid_keys = CLAUDE_CODE_KEYS if claude_variant == "code" else CLAUDE_PORTABLE_KEYS
        if name is None:
            errors.append("frontmatter name is required for Claude skills")
        else:
            if not isinstance(name, str) or not SKILL_ID_RE.match(name):
                errors.append("name must be lowercase letters/numbers/hyphens, no leading/trailing/double hyphen")
            if len(name) > 64:
                errors.append("name exceeds 64 characters")
            if name != root.name:
                errors.append(f"name {name!r} must match directory name {root.name!r}")
        for key in fm:
            if key not in valid_keys:
                errors.append(
                    f"frontmatter field '{key}' is not accepted by Claude {claude_variant} target"
                )
    else:
        if name != root.name:
            warnings.append(
                f"frontmatter name {name!r} is a display label; OpenCode skill ID comes from directory {root.name!r}"
            )
        if not SKILL_ID_RE.match(root.name) or len(root.name) > 64:
            warnings.append(
                f"directory id {root.name!r} is not portable kebab-case (recommended ^[a-z0-9]+(-[a-z0-9]+)*$, <=64 chars)"
            )
        for key in fm:
            if key not in OPENCODE_KEYS:
                warnings.append(f"frontmatter field '{key}' is not interpreted by OpenCode")

    check_file_refs(body, root, warnings)
    if target == "opencode":
        warn_matches(body, r"!\s*`[^`]+`|^\s*```!|\$ARGUMENTS\b|/mnt/user-data\b|/mnt/skills\b|CLAUDE_SKILL_DIR", "Claude-specific construct remains", warnings)
    else:
        warn_matches(body, r"<skill>|opencode\.json|opencode/autoinvoke", "OpenCode-specific construct remains", warnings)
        if claude_variant == "portable":
            warn_matches(body, r"\$\{CLAUDE_SKILL_DIR\}", "Claude Code path variable in portable .skill", warnings)
    return errors, warnings


def transform_body_wrapper(
    body: str,
    to: str,
    skill_id: str,
    claude_variant: str,
    warnings: list[str],
    changes: list[str],
):
    if to == "opencode":
        return rewrite_body_to_opencode(body, skill_id, warnings, changes)
    return rewrite_body_to_claude(body, claude_variant, warnings, changes)


def package_claude_skill(skill_dir: Path, skill_id: str, force: bool) -> Path:
    zip_path = skill_dir.parent / f"{skill_id}.skill"
    if zip_path.exists() and not force:
        raise ConversionError(f"{zip_path} exists; use --force to overwrite")
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{skill_id}/", "")
        for path in sorted(skill_dir.rglob("*")):
            rel = path.relative_to(skill_dir)
            if any(is_junk(part) for part in rel.parts):
                continue
            arcname = str(Path(skill_id) / rel)
            if path.is_dir():
                zf.writestr(arcname + "/", "")
            else:
                zf.write(path, arcname)
    return zip_path


def do_check(args):
    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise ConversionError(f"input not found: {input_path}")
    if args.to == "opencode" and input_path.is_file() and input_path.suffix == ".md":
        root = input_path.parent
        # flat markdown check: validate content directly without a directory name
        text = input_path.read_text(encoding="utf-8")
        try:
            fm, body, has_fm = split_frontmatter(text)
        except ConversionError as exc:
            print(f"ERROR  {exc}")
            return 1
        errors, warnings = [], []
        if not has_fm:
            warnings.append("no YAML frontmatter found")
        if "description" not in fm:
            warnings.append("description missing: OpenCode will not advertise this skill to the model")
        check_file_refs(body, input_path.parent, warnings)
        target_root = input_path.parent
    else:
        target_root = locate_skill_root(input_path)
        errors, warnings = validate_skill(target_root, args.to, args.claude_variant)
    for e in errors:
        print(f"ERROR  {e}")
    for w in warnings:
        print(f"WARNING {w}")
    if not errors:
        print(f"OK {args.to} skill: {target_root}")
    return 1 if errors else 0


def do_convert(args):
    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise ConversionError(f"input not found: {input_path}")
    out_parent = Path(args.out).expanduser().resolve()
    out_parent.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    changes: list[str] = []

    with tempfile.TemporaryDirectory(prefix="skill-convert-") as tmp:
        tmp_path = Path(tmp)
        extract_dir = tmp_path / "extract"
        if input_path.is_file() and input_path.suffix.lower() in {".skill", ".zip"}:
            extract_dir.mkdir()
            safe_extract_zip(input_path, extract_dir)
            root = locate_skill_root(extract_dir)
            source_id = root.name if root != extract_dir else input_path.stem
            if source_id.endswith(".skill"):
                source_id = source_id[:-6]
            flat_md_path = None
        elif input_path.is_file() and input_path.suffix.lower() == ".md":
            root = tmp_path / "flat"
            root.mkdir()
            shutil.copy2(input_path, root / "SKILL.md")
            source_id = input_path.stem
            flat_md_path = input_path
        elif input_path.is_dir():
            root = locate_skill_root(input_path)
            source_id = root.name
            flat_md_path = None
        else:
            raise ConversionError("input must be a .skill/.zip archive, a skill directory, or a flat .md skill")

        text = (root / "SKILL.md").read_text(encoding="utf-8")
        fm, body, has_fm = split_frontmatter(text)
        if not has_fm:
            warnings.append("input had no YAML frontmatter")
        if args.name:
            if args.to == "opencode":
                skill_id = slugify(args.name)
                if args.name != skill_id:
                    warnings.append(f"--name normalized to {skill_id!r}")
                if "name" not in fm:
                    fm["name"] = skill_id
            else:
                skill_id = slugify(args.name)
        else:
            skill_id = slugify(source_id)
            if skill_id != source_id:
                warnings.append(f"skill id normalized {source_id!r} -> {skill_id!r}")

        if args.to == "opencode":
            new_fm = transform_to_opencode(fm, skill_id, warnings, changes)
            body = transform_body_wrapper(body, "opencode", skill_id, args.claude_variant, warnings, changes)
            target_id = skill_id
        else:
            new_fm, target_id = transform_to_claude(fm, source_id, args.name, args.claude_variant, warnings, changes)
            body = transform_body_wrapper(body, "claude", target_id, args.claude_variant, warnings, changes)
            skill_id = target_id

        out_dir = out_parent / target_id
        if input_path.is_dir() and (
            out_dir.resolve() == input_path.resolve()
            or root.resolve() == out_dir.resolve()
            or out_dir.resolve().is_relative_to(root.resolve())
        ):
            raise ConversionError(
                f"refusing to overwrite input skill at {out_dir}; choose another --out or --name"
            )
        if out_dir.exists():
            if not args.force:
                raise ConversionError(f"output already exists: {out_dir} (use --force to replace)")
            shutil.rmtree(out_dir)

        copy_skill_files(root, out_dir, warnings)
        (out_dir / "SKILL.md").write_text(dump_skill(new_fm, body), encoding="utf-8", newline="\n")

        errors, check_warnings = validate_skill(
            out_dir, args.to, args.claude_variant if args.to == "claude" else "portable"
        )
        warnings.extend(check_warnings)

        zip_path = None
        if args.to == "claude" and args.package:
            zip_path = package_claude_skill(out_dir, target_id, args.force)

    for c in changes:
        print(f"CHANGED {c}")
    for w in warnings:
        print(f"WARNING {w}")
    for e in errors:
        print(f"ERROR   {e}")
    print(f"converted -> {out_dir} ({args.to}, id={target_id})")
    if zip_path:
        print(f"packaged  -> {zip_path}")
    if warnings:
        print("Review the warnings and do the semantic pass in the skill-converter SKILL.md before delivering.")
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Convert Agent Skills between Claude and OpenCode formats.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help=".skill/.zip archive, skill directory, or flat OpenCode .md file")
    parser.add_argument("--to", required=True, choices=["opencode", "claude"])
    parser.add_argument(
        "--out",
        default=".",
        help="parent directory for the converted <id>/ folder (default: current directory)",
    )
    parser.add_argument("--name", help="override output skill id/folder name (Claude name is slugified)")
    parser.add_argument(
        "--claude-variant",
        choices=["portable", "code"],
        default="portable",
        help="Claude target: portable Agent Skills/.skill fields (default) or Claude Code extensions",
    )
    parser.add_argument("--package", action="store_true", help="also create <id>.skill zip (Claude targets only)")
    parser.add_argument("--force", action="store_true", help="replace existing output folder/package")
    parser.add_argument("--check", action="store_true", help="validate INPUT against --to without converting")
    args = parser.parse_args(argv)
    if args.package and args.to != "claude":
        parser.error("--package is only valid with --to claude")
    if args.package and args.claude_variant == "code":
        parser.error(
            "--package creates a portable .skill archive; use --claude-variant portable (default)"
        )
    try:
        if args.check:
            return do_check(args)
        return do_convert(args)
    except ConversionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
