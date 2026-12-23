---
name: arabmaqamrock-manifest
description: Build an arabmaqamrock batch manifest for generate.py from songs supplied in almost any form — CSV/TSV, Excel (.xlsx), JSON/JSONL, a pandas DataFrame export, Markdown, or plain text — using the repo's base prompt plus maqam and mood, with lyrics copied verbatim and obvious typos or encoding glitches flagged. Use whenever the user wants an arabmaqamrock or YuE2 manifest/batch from songs, poems, lyrics, a spreadsheet, DataFrame, JSON, or text, not only from a Suno manifest.
---

# Arabmaqamrock manifest from any input

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/arabmaqamrock-manifest/`, and for a global install `~/.config/opencode/skills/arabmaqamrock-manifest/`). Use that base directory for bundled scripts and reference files; save working files in the current project directory.

## Convert

```bash
python3 <skill>/scripts/convert.py INPUT -o OUT.json --repo PATH/TO/arabmaqamrock
```

`INPUT` may be JSON/JSONL, CSV/TSV, Excel (`.xlsx`/`.xlsm`; legacy `.xls` needs pandas + xlrd), Markdown, or plain text. The format is inferred from the extension or contents; use `--format` if needed.

Always use the script. Do not retype or paste lyrics by hand: a model silently
"corrects" diacritics and Uthmanic marks (e.g. ٱلَّيَالِي).

If the songs are in an in-memory pandas DataFrame or Python object, serialize
them losslessly first with code — never retype lyrics:

```python
df.to_json("input.json", orient="records", force_ascii=False)
# or: df.to_csv("input.csv", index=False)
```

`--repo` is optional (clone https://github.com/akbargherbal/arabmaqamrock.git);
it makes the current `docs/base-prompt.md` win over the bundled copy.

### Manifest options

| Option | Default | Use |
|---|---|---|
| `--prefix v0323` | none | batch prefix in song names |
| `--poet antara` | workspace/collection/file name without date | default name slug; per-record `poet`/`artist` overrides |
| `--repeat N` | 1 | takes per song |
| `--cot off\|melody\|full` | melody | as in `manifests/v0322_01.json` |
| `--score run1=scores/x.abc:8` | no score | only when the user gives a name and path; `:8,9` limits it to those track numbers, without it every song gets it |

### Input options

| Option | Use |
|---|---|
| `--maqam X`, `--mood "..."` | fallback for records that have no maqam or mood |
| `--title-col`, `--lyrics-col`, `--style-col`, `--maqam-col`, `--mood-col`, `--poet-col` | map arbitrary column/key names to the expected fields |
| `--sheet NAME\|N` | Excel worksheet name or 1-based index (default: first) |
| `--format json\|jsonl\|csv\|tsv\|xlsx\|xls\|text` | force a format instead of inferring |
| `--encoding cp1256` | text encoding for CSV/JSON/text (default: `utf-8-sig`) |

Accepted shapes, field aliases, and plain-text syntax are in
`<skill>/references/input-formats.md`. Read it when an input does not parse or
uses unfamiliar fields.

## Rules the script applies

- Duplicate records with the same title, lyrics, style, maqam, mood and poet
  (for example Suno A/B takes) become one song.
- Style = base prompt, `Maqam X, <Western name>`, then `mood: "..."` only if the
  input has one. The rest of an input style/prompt is dropped.
- Maqam comes from a `maqam` field, or `Maqam X` / a listed maqam name in style
  text. Mood comes from a `mood` field or `mood:` in style text.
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
