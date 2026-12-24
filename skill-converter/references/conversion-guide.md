# Claude ↔ OpenCode skill conversion guide

Verified **2026-12-23** against OpenCode V2 docs (`https://opencode.ai/docs/skills/`, environment binary OpenCode v2.6.5), Claude Code skills docs (`https://code.claude.com/docs/en/skills`), and the Agent Skills spec (`https://agentskills.io/specification`). If behavior/fields below are missing or an error contradicts them, re-check those pages and update this reference.

## 1. Layout and formats

Both harnesses use the Agent Skills directory convention:

```text
skill-name/
├── SKILL.md          # required: YAML frontmatter + Markdown instructions
├── scripts/          # optional executable helpers
├── references/       # optional on-demand docs
├── assets/           # optional templates/data
└── ...
```

- **Claude `.skill` packages** are zip archives (also commonly `.zip`). Standard archive layout has one top-level folder: `skill-name/SKILL.md`, `skill-name/scripts/...`. Flat-root archives (`SKILL.md` at zip root, as in `abc-score-critic.skill`) exist in the wild; read both, emit the standard top-level-folder form.
- **OpenCode** has no `.skill` archive format. It reads:
  - directory form (recommended when there are supporting files): `<source>/<id>/SKILL.md`
  - flat form for single-file skills: `<source>/<id>.md`
  - nested grouping is allowed: `<source>/teams/<id>/SKILL.md` has ID `<id>`; a folder containing `SKILL.md` is one skill; max search depth is six directories; hidden files/dirs and `node_modules` are skipped.
- **OpenCode skill ID** comes from the path, not frontmatter: folder name for `<id>/SKILL.md`, filename stem for `<id>.md`. IDs are exact and case-sensitive. Keep portable IDs lowercase kebab (`^[a-z0-9]+(-[a-z0-9]+)*$`, 1–64 chars). Frontmatter `name` is only a display label.
- **Claude** requires `name` + directory to be lowercase kebab ≤64 chars and match; description 1–1024 chars. Claude Code accepts extensions (see §2), but `.skill` upload/API packaging accepts only the Agent Skills portable fields.
- Reference files from `SKILL.md` using paths relative to the skill root, one level deep where practical. In OpenCode shell commands, cwd is the user's project, not the skill folder: prefix bundled paths with `<skill>/` and include the base-directory note (`convert_skill.py` adds one automatically).

## 2. Discovery and install locations

### OpenCode (V2)

| Scope | Paths |
| --- | --- |
| Global | `~/.config/opencode/skills` |
| Global compatibility | `~/.claude/skills`, `~/.agents/skills` |
| Project | `.opencode/skills` |
| Project compatibility | `.claude/skills`, `.agents/skills` |
| Explicit config sources | `skills: [...]` array in `opencode.json(c)` (relative to active working directory, `~/...`, absolute path, or HTTP catalog) |

- Project `.opencode/skills` is searched from the current directory up through ancestor directories.
- Precedence low → high: built-in skills; `.claude/skills` global then farthest ancestor → cwd; `.agents/skills`; `~/.config/opencode/skills`; project `.opencode/skills`; explicit `skills` config entries. Later sources override same ID.
- OpenCode already discovers Claude-format directories via compatibility paths. Still convert: Claude-only paths/tools/fields break at runtime, and `.skill`/zip files are not loaded at all.
- Model advertisement requires a `description`; description is what triggers the skill. Skills without a description or with `metadata.opencode/autoinvoke: false` (or `disable-model-invocation: true`) are hidden from the model list but can still be loaded by exact ID.
- Loaded skills report their base directory; supporting file contents are not auto-loaded (sample up to 10 paths). Use `<skill>` as the base-directory placeholder and keep files reachable.
- Permissions use `action: "skill"`, `resource: <id>` in `opencode.json`/agent permissions (allow/ask/deny); not controlled by `allowed-tools` in `SKILL.md`.

### Claude

| Scope | Path |
| --- | --- |
| Personal/global | `~/.claude/skills/<skill-name>/SKILL.md` |
| Project | `.claude/skills/<skill-name>/SKILL.md` (also parent dirs up to repo root; nested `.claude/skills` loads when Claude works in that subdir) |
| Plugin | `<plugin>/skills/<skill-name>/SKILL.md` |
| Additional dirs | `.claude/skills/...` in a `--add-dir` directory / Agent SDK additional directories |
| Enterprise | `.claude/skills/...` in the managed settings directory |
| claude.ai / API | Uploaded/packaged `.skill` archive; portable frontmatter only |

- Legacy `.claude/commands/*.md` files still load as commands (no `name`/`paths` fields); prefer skills for multi-file resources.
- Claude Code supports symlinked skill folders (enterprise/personal/project) and bundles plugin skills; avoid reserved folder names `synced` and `anthropic-skills`.
- Claude Code monitors skills for live edits within a session. Invocation is `/<name>` or automatic by description; frontmatter `name` sets the command name when present.

## 3. Frontmatter crosswalk

### Agent Skills portable fields (accepted everywhere)

| Field | Required | Constraints / notes |
| --- | --- | --- |
| `name` | Yes for portable spec; OpenCode optional | 1–64 chars; lowercase letters/digits/hyphens only; no leading/trailing hyphen; no `--`; must match parent folder for Claude |
| `description` | Yes/recommended | 1–1024 chars; says what it does and when to use it; primary trigger text |
| `license` | No | license name or bundled license reference |
| `compatibility` | No | ≤500 chars; environment/dependency requirements |
| `metadata` | No | map of string keys to string values; unique key prefixes recommended |
| `allowed-tools` | No | Experimental; space-separated pre-approved tools; Claude Code enforces its own syntax, OpenCode ignores it |

### Claude Code extension fields → OpenCode

| Claude Code field | OpenCode behavior / conversion action |
| --- | --- |
| `disable-model-invocation: true` | OpenCode V2 accepts it with the same effect (hides from model list, loadable explicitly). Keep. Equivalent OpenCode-native metadata: `metadata: {opencode/autoinvoke: false}`. |
| `when_to_use` | Not read by OpenCode; merge trigger phrasing into OpenCode `description` (converter appends if combined length ≤1024; otherwise warns). |
| `argument-hint` | No OpenCode SKILL.md equivalent; rewrite instructions in plain words (or use OpenCode command/config if available); warn user. |
| `arguments` / `$ARGUMENTS` / `$1` | No OpenCode skill-argument mechanism; rewrite as instructions about the user's request/inputs. |
| `user-invocable` | No OpenCode equivalent; remove, warn. |
| `disallowed-tools` | No SKILL.md equivalent; use OpenCode permissions/agent config if needed. |
| `model`, `effort` | No SKILL.md equivalent; use OpenCode agent/model config. |
| `context: fork`, `agent`, `background` | No SKILL.md equivalent; rewrite as explicit subagent delegation instructions if the OpenCode agent has subagents, otherwise remove and warn. |
| `hooks` | No OpenCode SKILL.md equivalent; adapt to OpenCode plugin/config hooks; warn user. |
| `paths` | No SKILL.md path-scoping equivalent; remove or mention applicability in `description`/body. |
| `shell` | No equivalent; command blocks themselves are Claude Code-specific (see §4). |

### OpenCode / portability → Claude

| Source | Claude target action |
| --- | --- |
| `metadata.opencode/autoinvoke: false` | Claude Code variant: set `disable-model-invocation: true`. Portable `.skill`: remove and warn (portable spec cannot enforce invocation control; field would be rejected by upload/package validation). |
| OpenCode display `name` (e.g. `"Session Debugger"`) | Must become lowercase kebab and match folder (`session-debugger`). Converter slugifies and warns; update body mentions if needed. |
| `disable-model-invocation` | Keep for Claude Code; remove for portable `.skill` (not one of the six allowed keys). |
| `metadata` other keys | Preserve; ensure values are strings for portable metadata. |
| `license` / `compatibility` | Preserve; `compatibility` ≤500 chars. |

- **Portable `.skill` / claude.ai / Skills API** reject any unexpected key with a hard error, e.g. `Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name`. Keep only the six fields.
- **Claude Code** accepts every field in its documentation table (including `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context`, `agent`, `background`, `hooks`, `paths`, `shell`). Unknown fields are ignored silently.
- Claude Code frontmatter must start on the file's **first line** with `---`; malformed YAML loads skill body with no metadata.
- Claude Code displays `<`/`>` in descriptions as HTML entities; use `[placeholder]` or `argument-hint` there.
- Claude Code `description` + `when_to_use` in the skill listing is capped at 1,536 chars; put key use case first.

## 4. Body, path, and feature conversion

### Paths and environment

| Source construct | OpenCode target | Claude target |
| --- | --- | --- |
| `${CLAUDE_SKILL_DIR}` | `<skill>` (base directory reported at load; no variable substitution documented) | Claude Code: keep `${CLAUDE_SKILL_DIR}`; portable `.skill`: skill-root-relative path |
| `${CLAUDE_PROJECT_DIR}` | `.` (session project cwd) | Claude Code: keep; portable: workspace wording |
| `${CLAUDE_PLUGIN_ROOT}` | `<skill>` only for a single-skill plugin; otherwise rewrite per plugin | Claude Code plugin: keep; otherwise skill-root path |
| `/mnt/user-data/outputs` | `outputs/` in project/working dir | workspace output folder |
| `/mnt/user-data/uploads` | `inputs/` or the user's provided path | user-provided path |
| `/mnt/skills/...` | `<skill>/...` or remove | bundled `references/`/`assets/` path |
| `~/.config/opencode/skills`, `.opencode/skills` | keep | `~/.claude/skills`, `.claude/skills` |
| `<skill>/...` | keep | Claude Code: `${CLAUDE_SKILL_DIR}/...`; portable: relative path |
| `opencode.json` skill permissions, `skill://` URIs, `@skill-id` self-mention | keep for OpenCode | replace with Claude permission/`/name` wording or remove |
| `python scripts/...` | `python3 <skill>/scripts/...` | `python3 ${CLAUDE_SKILL_DIR}/scripts/...` (code) or relative path (portable) |

- Neither Claude Code's shell nor OpenCode's shell is guaranteed to have the skill folder as cwd. Always resolve scripts/reference paths from the skill base directory; make scripts compute `Path(__file__).resolve().parent` for sibling imports/assets.
- Convert `python` invocations to `python3` if the target environment may only expose `python3` (converter rewrites `python ` in SKILL.md).
- Check scripts and reference docs too, not only `SKILL.md`, for `/mnt/user-data`, hardcoded skill install paths, `CLAUDE.md`, and tool-name dependencies.
- If bundled resources live in `scripts/`, `references/`, `assets/`, prefix relative mentions with `<skill>/` in OpenCode and add the base-directory note (converter does this).

### Claude Code-only body features → OpenCode

These have no documented OpenCode `SKILL.md` equivalent; the converter leaves/warns and you must rewrite them:

| Claude Code feature | OpenCode rewrite |
| --- | --- |
| Dynamic injection inline: `` !`command` `` | Add an explicit workflow step telling the agent to run `command` and use its output. |
| Dynamic fenced block ```` ```! ... ``` ```` | Add explicit shell step with the commands; do not rely on automatic pre-processing. |
| `$ARGUMENTS`, `$1`, positional args, `arguments` frontmatter | Describe inputs in plain language and work with the user's request or files; no skill arg templating. |
| `context: fork`, `agent`, `background` | Explicitly instruct delegation if a subagent tool exists; otherwise remove. |
| Skill-scoped hooks, `paths` gating, `model`/`effort`, `user-invocable`, `disallowed-tools` | Remove from skill; configure equivalent behavior in OpenCode config/agents/permissions/plugins or state it as workflow text. |
| Claude Code tool names (`Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `Task`, `WebFetch`, `WebSearch`, `AskUserQuestion`, `present_files`, `SendUserFile`, `TodoWrite`) | Use tool-agnostic wording ("read the file", "run the command", "search files", "ask the user", "fetch the URL"). Do not hardcode OpenCode tool names either; names vary by harness/config. |
| `CLAUDE.md` project instructions | Use `AGENTS.md`/project instructions wording appropriate to the target (verify if unsure). |

### Scripts and dependencies

- Keep scripts self-contained; document non-stdlib dependencies in `SKILL.md` or `compatibility`.
- Add sibling import robustness where appropriate:
  ```python
  import sys
  from pathlib import Path
  sys.path.insert(0, str(Path(__file__).resolve().parent))
  ```
- Respect executable bits on `.py`/`.sh` files (converter restores them for `scripts/` and shebang files).
- Exclude `__pycache__`, `*.pyc`, `.pytest_cache`, `.DS_Store`, `.git`, `node_modules`, `.package-version` from converted output/archives. Run smoke tests with `PYTHONDONTWRITEBYTECODE=1`.
- Do not execute untrusted skill scripts during conversion; inspect/compile first. Smoke test only trusted skills, in a temporary cwd.

## 5. Packaging `.skill` (Claude target)

- Standard zip layout: top-level `<name>/` directory containing `SKILL.md`, `scripts/`, `references/`, `assets/`, etc. `convert_skill.py --to claude --package` emits this and drops junk.
- `.skill` archive may be flat-root (existing packages vary); the converter accepts both forms on input.
- Only **portable** frontmatter is valid in distributed `.skill` packages for claude.ai/API (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`). Claude Code extensions must be removed or kept only in a Claude Code directory install.
- Name/folder constraints: lowercase kebab ≤64 matching folder; description ≤1024; `compatibility` ≤500. `convert_skill.py` errors rather than silently truncating descriptions.
- OpenCode has no archive format: do not deliver a `.skill` zip to OpenCode; convert it to `<id>/SKILL.md` under `.opencode/skills` or `~/.config/opencode/skills`.

## 6. Validation checklist

Run after conversion and again after manual edits:

```bash
SKILL_DIR=~/.config/opencode/skills/skill-converter
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTDIR --to opencode --check
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTDIR --to claude --check
python3 "$SKILL_DIR/scripts/convert_skill.py" OUTDIR --to claude --claude-variant code --check
```

- [ ] `SKILL.md` exists and frontmatter parses as a YAML mapping.
- [ ] Target frontmatter rules: Claude portable six fields only; Claude Code fields valid; OpenCode ID from folder name; description present for discovery.
- [ ] Name/folder agree for Claude; OpenCode display name/ID mismatch is intentional and explained if not.
- [ ] Referenced `scripts/`, `references/`, `assets/` paths exist (script checks).
- [ ] No unsupported target constructs remain (`!` injection, `$ARGUMENTS`, `/mnt/user-data`, `<skill>` toward Claude, OpenCode terms toward Claude, etc.).
- [ ] `grep -rnE '(/mnt/user-data|CLAUDE_SKILL_DIR|/mnt/skills|<skill>|opencode\.json|opencode/autoinvoke)' OUTDIR` reviewed.
- [ ] Python files compile in memory; executable bits set; no caches/junk in output.
- [ ] Safe smoke test passes from a temp cwd for CLI skills (`PYTHONDONTWRITEBYTECODE=1`).
- [ ] If `--package`: archive has one top-level `<name>/` folder, includes only skill files, excludes junk; `.skill` name matches skill.

## 7. Real conversion notes / gotchas

- `arabic-poem-abc.skill`: nested wrapper folder; Claude.ai output path `/mnt/user-data/outputs` became `outputs/`; `python` commands became `python3`; relative `scripts/` and `references/` references got `<skill>/` prefixes plus the base-directory note; converter cannot know to rewrite prose like "If there is no code execution" → "If shell execution is unavailable" — do that in the semantic pass; scripts import sibling via `sys.path` and worked unchanged in a smoke test.
- `abc-score-critic.skill`: flat-root zip (`SKILL.md`, `scripts/` at root); extracted to `abc-score-critic/`; its relative `scripts/...` and `references/...` mentions were prefixed for OpenCode; scripts stdlib-only, no manual rewrite needed. The archive itself had no top-level folder, so converter uses the archive stem as ID.
- Reverse conversion of a converted OpenCode skill: portable target strips `<skill>/` back to skill-root-relative paths; Claude Code target rewrites to `${CLAUDE_SKILL_DIR}/...`. Base-directory note wording (`OpenCode reports…`) and OpenCode/Claude-specific prose still need a quick semantic pass; converter warns about leftovers.
- OpenCode `name` is only a label; changing folder name changes ID. Claude requires `name` == folder, so an OpenCode display label like `"Git Release"` must become folder/name `git-release`.
- Claude Code's compatibility discovery means unmodified Claude skill directories may load in OpenCode, but Claude-only paths (`/mnt/...`), `${CLAUDE_SKILL_DIR}`, dynamic injections, args, hooks, and `allowed-tools` assumptions will misbehave. Always convert.
- Claude Code `disable-model-invocation` works in OpenCode too, but it is not portable to `.skill` upload; use `metadata.opencode/autoinvoke: false` for OpenCode-native hidden skills.
- Claude Code `description`/`when_to_use` angle brackets display escaped; prefer square-bracket placeholders in Claude targets.

## 8. Sources

- OpenCode Skills docs: `https://opencode.ai/docs/skills/` (V2 docs, fetched 2026-12-23; local binary v2.6.5)
- Claude Code Skills docs: `https://code.claude.com/docs/en/skills` (fetched 2026-12-23)
- Agent Skills specification: `https://agentskills.io/specification` (fetched 2026-12-23)
- `convert_skill.py` in this skill encapsulates the mechanical changes described above.
