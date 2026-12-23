---
name: suno-to-arabmaqamrock
description: Convert a Suno workspace manifest (JSON with a "tracks" list holding styles and lyrics) into an arabmaqamrock batch manifest for generate.py, using the repo's base prompt plus maqam and mood, with lyrics copied verbatim and obvious typos or encoding glitches flagged. Use whenever the user uploads or mentions a Suno manifest, a suno_*_workspace_manifest.json, or wants Suno songs, lyrics or prompts moved to arabmaqamrock / YuE2, even if they only say "convert these".
---

# Suno manifest to arabmaqamrock manifest

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/suno-to-arabmaqamrock/`, and for a global install `~/.config/opencode/skills/suno-to-arabmaqamrock/`). Use that base directory for bundled scripts and reference files; save working files in the current project directory.

## Convert

```bash
python3 <skill>/scripts/convert.py INPUT.json -o OUT.json --repo PATH/TO/arabmaqamrock
```

Always use the script. Do not retype or paste lyrics by hand: a model silently
"corrects" diacritics and Uthmanic marks (e.g. ٱلَّيَالِي).

`--repo` is optional (clone https://github.com/akbargherbal/arabmaqamrock.git);
it makes the current `docs/base-prompt.md` win over the bundled copy.

| Option | Default | Use |
|---|---|---|
| `--prefix v0323` | none | batch prefix in song names |
| `--poet antara` | workspace name without date | name slug |
| `--repeat N` | 1 | takes per song |
| `--cot off\|melody\|full` | melody | as in `manifests/v0322_01.json` |
| `--score run1=scores/x.abc:8` | no score | only when the user gives a name and path; `:8,9` limits it to those track numbers, without it every song gets it |

## Rules the script applies

- Suno tracks with the same title, lyrics and styles (A/B takes) become one song.
- Style = base prompt, `Maqam X, <Western name>`, then `mood: "..."` only if the
  Suno style has one. The rest of the Suno prompt and `exclude_styles` are dropped.
- Never invent a mood or a Western name for an unlisted maqam.
- Lyrics start with `///***///` and end with `[End]`; otherwise unchanged.

## Validate

From the repo, with OUT.json inside `manifests/` (so `base_dir: ".."` resolves):

```bash
python3 generate.py manifests/OUT.json --dry-run
```

## Typos and encoding glitches only

Do not proofread the lyrics. No spelling, grammar, vowelling, meter or
variant-reading review, and no suggestions for improving the text.

Speak up only when something points to an accidental typo or encoding glitch:
a hit under the script's LYRIC CHECKS, or visibly broken text (garbled or stray
characters, a foreign letter inside a word). Unusual, phonetic or Uthmanic
spelling is not a sign of either. Quote the song and line, say what looks
broken, and leave the lyrics unchanged. If nothing qualifies, say nothing about
spelling.

## Report

Give: song count, warnings, songs without mood, any glitches (only if found), dry-run result.
