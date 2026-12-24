---
name: skill-converter
description: Convert Agent Skills between Claude and OpenCode formats — unpack or package .skill archives, normalize SKILL.md frontmatter, rewrite paths/tool assumptions, and install to the right discovery directory. Use whenever the user asks to convert, port, migrate, package, unpack, or adapt a skill (Claude skill, .skill file, SKILL.md, Claude Code/Claude.ai skill, OpenCode skill, agent skill) between Claude and OpenCode, or asks to turn an existing skill into an OpenCode-compatible skill or vice versa.
---

# Skill converter

Convert an Agent Skill between Claude (`.skill`/zip, `.claude/skills`, `~/.claude/skills`) and OpenCode (`.opencode/skills`, `~/.config/opencode/skills`, directory or flat `.md`). Preserve the original input; write the converted skill as a new `<id>/` directory, optionally packaged as `<id>.skill`.

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; likely `~/.config/opencode/skills/skill-converter/`). Put converted working files in the current project or the requested output directory.

## Read first

- `<skill>/references/conversion-guide.md` — the source of truth for format rules, frontmatter crosswalk, path/tool/feature translations, discovery directories, packaging, validation, and known gotchas. Read it before converting; do not re-research these basics unless a field/behavior is missing from it or an error contradicts it.
- `<skill>/scripts/convert_skill.py --help` — deterministic mechanical converter (needs Python 3 + PyYAML; this environment has both).

## Workflow

### 1. Determine direction and deliverable

| Input | Request | Command |
| --- | --- | --- |
| Claude `.skill` / `.zip` / Claude skill directory | OpenCode skill | `--to opencode` |
| OpenCode skill directory or flat `.md` | Claude skill directory | `--to claude --claude-variant code` (for Claude Code features) or `--claude-variant portable` (default; claude.ai/API `.skill` compatible) |
| OpenCode skill | Shareable `.skill` archive | `--to claude --package` (portable variant only) |

Defaults: produce a portable skill directory `<out>/<id>/`; preserve the original archive/directory untouched. If the user says "Claude skill" and wants a `.skill` file, use `--to claude --package` (portable). Use `--claude-variant code` only when the target is Claude Code and the skill needs Claude Code fields (`when_to_use`, `argument-hint`, `allowed-tools` pre-approval, hooks, `context: fork`, `paths`, etc.); portable `.skill` packages reject those fields.

### 2. Run the mechanical converter

```bash
SKILL_DIR=~/.config/opencode/skills/skill-converter   # or the base directory OpenCode reported
python3 "$SKILL_DIR/scripts/convert_skill.py" INPUT --to opencode --out .opencode/skills
# or
python3 "$SKILL_DIR/scripts/convert_skill.py" INPUT --to claude --out .claude/skills --package
```

Useful flags: `--name ID` (override folder/id), `--force` (replace existing output), `--claude-variant portable|code`, `--package` (Claude only; creates `<id>.skill` next to the folder). It extracts archives safely (zip-slip/symlink checks), detects root vs single-wrapper-folder layouts, normalizes frontmatter, rewrites known paths, copies resources, skips caches/junk, marks scripts executable, validates, and reports `CHANGED`/`WARNING`/`ERROR` lines.

If it exits with an error, fix the cause and rerun (for example a description over 1024 characters, a missing description, an existing output without `--force`, or an unsupported archive layout). Do not hand-edit the generated output in place unless you are doing the semantic pass below.

### 3. Semantic pass (mandatory — the script is mechanical only)

Read every `WARNING` and `<skill>/references/conversion-guide.md`, then edit the **output** `SKILL.md` (and any bundled docs/scripts) as needed:

- **To OpenCode**
  - Ensure a base-directory note is present when the skill uses bundled files, and use `<skill>/scripts/...`, `<skill>/references/...` in commands; OpenCode passes the skill base directory at load, not as shell cwd. Scripts should resolve paths from `Path(__file__).resolve().parent` when needed.
  - Rewrite Claude-only constructs flagged by the converter: dynamic command injection (`!` followed by a backtick-quoted command), fenced `!` command blocks, `$ARGUMENTS`/`$1`/`arguments`, `context: fork`, hooks, `paths`, `model`/`effort`, `user-invocable`, `disallowed-tools`, `argument-hint`, plugin-root variables. OpenCode has no documented SKILL.md equivalent; turn them into explicit workflow steps, plain instructions, or point to OpenCode config/permissions/commands.
  - Remove Claude.ai environment assumptions from prose **and scripts**: `/mnt/user-data/outputs` → `outputs/`, `/mnt/user-data/uploads` → `inputs/` or the user's actual path, `/mnt/skills/...` → the skill directory or workspace; `python` commands → `python3`. Never assume `/mnt` exists.
  - Replace Claude Code tool names (`Read`, `Bash`, `Task`, `AskUserQuestion`, `present_files`, …) with tool-agnostic wording ("read the file", "run the command", "ask the user").
  - Check description keywords still trigger the skill in OpenCode; merge `when_to_use` if needed.
- **To Claude**
  - Portable target (`.skill`/claude.ai/API): frontmatter must contain only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`; `name` lowercase kebab ≤64 and matching folder; `description` 1–1024 chars. Strip OpenCode-only wording/paths; use skill-root-relative paths; drop `metadata.opencode/autoinvoke` (can't enforce in `.skill`) and tell the user.
  - Claude Code target: `${CLAUDE_SKILL_DIR}/...` replaces `<skill>/...`; `.opencode/skills` → `.claude/skills`; `metadata.opencode/autoinvoke: false` → `disable-model-invocation: true`; OpenCode `@skill-id` mention → `/skill-name` or plain wording. Replace OpenCode-specific terms (`opencode.json`, `skill://`, "OpenCode reports…") with Claude equivalents.
- Search the whole output tree, not just `SKILL.md`, for old environment paths/tokens:
  ```bash
  grep -rnE '(/mnt/user-data|CLAUDE_SKILL_DIR|/mnt/skills|<skill>|opencode\.json|\.skill)' OUTPUT_DIR
  ```
- Do not execute untrusted skill code just to test it. Inspect scripts, compile them in memory, and only run a smoke test if the skill is trusted.

### 4. Validate and smoke-test

```bash
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTPUT_DIR --to opencode --check
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTPUT_DIR --to claude --check
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTPUT_DIR --to claude --claude-variant code --check
```

Also: compile every `.py` file in memory (`compile(path.read_text(), path, "exec")`), confirm referenced `scripts/`/`references/`/`assets/` paths exist, run a safe smoke test from a temporary working directory when the skill is a CLI/tool (with `PYTHONDONTWRITEBYTECODE=1`, so no `__pycache__` lands in the skill), and inspect a `.skill` archive listing to confirm a single top-level `<id>/` folder and no junk.

### 5. Deliver / install and report

- **OpenCode**: copy or write the skill folder to `.opencode/skills/<id>/` (project) or `~/.config/opencode/skills/<id>/` (global/system). Do not install a `.skill` zip for OpenCode as-is; OpenCode does not load zip archives. OpenCode detects skills live; a new session/listing picks it up. Invoke with the skill tool using ID `<id>` (or `@<id>` in a prompt).
- **Claude**: copy to `.claude/skills/<name>/` (project) or `~/.claude/skills/<name>/` (personal), or deliver `<name>.skill` for upload to claude.ai (portable frontmatter only). Invoke with `/<name>` in Claude Code.

When done, report concisely:
- output path(s) and direction; original left untouched;
- what the converter changed and which manual edits you made;
- any unresolved warnings (unsupported Claude features, dependencies, smoke test skipped/failed);
- install/invocation command for the target and, if packaged, the `.skill` path.
