---
name: arabmaqamrock-manifest
description: Build an arabmaqamrock or YuE2 batch manifest from songs, poems or lyrics (CSV, Excel, JSON, Markdown, text). Use when asked for a manifest or batch, even if not from Suno.
---

# Arabmaqamrock manifest from any input

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/arabmaqamrock-manifest/`, and for a global install `~/.config/opencode/skills/arabmaqamrock-manifest/`). Use that base directory for bundled scripts and reference files; save working files in the current project directory.

## Environment

- `<skill>` is this skill's folder: the base directory OpenCode reports when the skill loads. It is read-only; use it for bundled scripts and references.
- Work in the current project working directory. Use the user's actual paths for supplied files.
- The script uses the standard library only (legacy `.xls` also needs pandas + xlrd).
- Deliver by writing or copying the manifest to `outputs/` and report its path to the user.
- Do the steps in order.

## Start

If no lyrics were supplied, ask for them once. Otherwise proceed and list any assumptions in the report.

Prefer an uploaded file. If lyrics were only pasted in chat, save them once to a file with a quoted heredoc (`<<'EOF'`), exactly as pasted, and say in the report that this copy was not byte-checked against the original.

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
| `--score run1=scores/x.abc:8` | no score | when scores are supplied, follow **Scores** below; `:8,9` limits it to those track numbers, without it every song gets it |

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

## Scores

When the user supplies score files (`.abc`), link each one to its song. A path
or naming scheme the user asks for wins. Otherwise, apply this without asking:

- Path: `scores/lahn/<version>/<name>.abc`, e.g. `scores/lahn/v0170_01/kurd_antara_01.abc`.
- `<version>` is the batch version the user gives (`v0170_01`). If only `v0170`
  is known (e.g. from the upload name), use `v0170_01`; if there is none, ask.
  The manifest is `<version>.json` and `--prefix` is the part before `_` (`v0170`).
- `<name>` is `<maqam>_<poet>_<NN>`, lowercase ASCII; `NN` is the track number,
  so the song name is `<prefix>_<name>`. Never keep generic names like `score.abc`.
- Each score is its own song. Give records that share lyrics distinct titles (the
  source folder name works), or the script merges them into one.
- Pass one `--score <name>=scores/lahn/<version>/<name>.abc:<track>` per score.
  Copy the files with code; do not edit their contents.
- Deliver a zip containing `manifests/<version>.json` and `scores/lahn/<version>/`,
  plus the manifest on its own. Report the source folder → new name mapping.

For the dry run, copy the `scores/` folder into the cloned repo too.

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

The dry run needs the repo. If GitHub is reachable:

```bash
# Run from the project working directory that contains outputs/
git clone --depth 1 https://github.com/akbargherbal/arabmaqamrock.git
cp outputs/OUT.json arabmaqamrock/manifests/
cd arabmaqamrock && python3 generate.py manifests/OUT.json --dry-run
```

If the clone or dry run cannot run, still deliver the manifest and report that it was not validated.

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
