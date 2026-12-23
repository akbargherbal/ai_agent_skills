# Input formats and normalization

The converter copies lyrics by code. It never asks a model to transcribe,
retype, or normalize Arabic text.

## Supported inputs

| Input | Detection / behavior |
|---|---|
| JSON | `.json`, or `--format json`. Accepts a Suno workspace manifest (`tracks` list), a `songs`/`records`/`items`/`rows` list, a top-level list of records, a single song object, a mapping of title → lyrics string, a mapping of title → record, or JSONL lines as a fallback. |
| JSONL | `.jsonl`, `.ndjson`, or `--format jsonl`. One JSON object per line; `pandas.DataFrame.to_json(..., orient="records", lines=True)` works. |
| CSV / TSV | `.csv`, `.tsv`, `.tab`. Header row required. Delimiter is sniffed (`,`, tab, `;`, `|`); `.tsv` defaults to tab. Quoted multiline lyrics are preserved. |
| Excel `.xlsx` / `.xlsm` | First worksheet by default; choose with `--sheet NAME` or `--sheet 2` (1-based). Parsed with the Python standard library. |
| Excel `.xls` | Only if `pandas` and `xlrd` are installed; otherwise save as `.xlsx` or CSV. |
| Plain text / Markdown | `.txt`, `.md`, `.markdown`, or any unrecognized text file. See below. |

No third-party packages are required except for legacy `.xls`.

## In-memory pandas DataFrames

Serialize without retyping lyrics:

```python
df.to_json("input.json", orient="records", force_ascii=False)
# or
df.to_csv("input.csv", index=False)
```

Flatten MultiIndex columns first if needed, rename columns to the aliases below
(or pass `--lyrics-col` etc.), and pass the exported file to the converter.
Do not convert NaN lyrics to invented text: empty rows are skipped with a
warning.

## Field aliases

Column/key names are matched case-insensitively after replacing spaces and
punctuation with underscores.

| Field | Recognized names (first non-empty wins) |
|---|---|
| `title` | `title`, `original_title`, `assigned_filename`, `name`, `song`, `song_name`, `track`, `track_title`, `poem`, `poem_title` |
| `lyrics` | `lyrics`, `lyric`, `lyrics_text`, `text`, `words`, `poem_text`, `verse`, `verses`, `body`, `arabic_lyrics`, `full_lyrics`, `content` |
| `lyrics_file` | `lyrics_file`, `lyrics_path`, `lyrics_txt_file` (relative to the input file) |
| `styles` | `styles`, `style`, `style_prompt`, `prompt`, `caption`, `tags`, `suno_style`, `genre`, `description` |
| `maqam` | `maqam`, `makam`, `maqam_name` |
| `mood` | `mood`, `moods`, `emotion`, `emotions`, `vibe` |
| `poet` | `poet`, `artist`, `author`, `singer`, `performer`, `poet_name` |

Use `--title-col`, `--lyrics-col`, `--style-col`, `--maqam-col`, `--mood-col`,
`--poet-col` for names not in the table. List values for lyrics join with
newlines; list values for styles/moods join with commas.

### Maqam and mood

- A separate `maqam` field may hold `Hijaz`, `Maqam Hijaz`, etc. Aliases
  (`hejaz`/`hijazi`, `kurdi`, `nahawend`/`nihavend`) map to the base-prompt
  maqam names.
- If no `maqam` field exists, style text is searched for `Maqam X`; if none,
  for a known maqam name from the base prompt.
- A separate `mood` field is used verbatim (outer quotes/punctuation trimmed).
  Otherwise `mood: "..."` or `Mood: ...` is read from style text.
- `--maqam` and `--mood` supply a fallback only when a record has none.
- Unlisted maqams are kept by name but get no Western scale name and produce a
  warning. An absent mood produces a style without `mood:`; report those songs
  without inventing one.

## Plain text and Markdown

A file with no song separators or metadata is one song: the filename stem is
its default title, and the whole file is its lyric text.

Multiple songs can be separated by any of:

1. Markdown headings `# Title` or `## Title` (one song per heading).
2. Lines of three or more `-`, `=`, or `*` (`---`, `===`, `***`).
3. Repeated metadata blocks starting with `Title:`, each at the start of a
   blank-line-separated block.

At the start of each song (after its heading or separator), consecutive
metadata lines are read until the first lyric line:

```text
Title: 01 - Opening
Maqam: Hijaz
Mood: longing, warm
Artist: Test Poet
Style: Maqam Hijaz, mood: "longing, warm"

سطر أول
سطر ثاني
```

Recognized metadata keys: `Title`/`Name`/`Song`, `Maqam`/`Makam`,
`Mood`/`Moods`, `Artist`/`Poet`/`Author`, and
`Style`/`Styles`/`Prompt`/`Caption` (`Style` lines are concatenated and then
searched for maqam/mood like any style text). Blank lines before or after the
metadata block are consumed; leading/trailing separator lines are removed.
After metadata, every remaining line is lyric text verbatim, including blank
lines and interior lines that happen to look like `---`.

If a metadata block appears above a `---` separator, it is attached to the
following lyric chunk.

## JSON shapes

Recognized containers: `tracks` (Suno), `songs`, `records`, `items`, `rows`;
nested under `data`/`result`/`results`/`payload` up to two wrappers. A top-level
array works directly. A mapping whose values are strings is treated as
`title -> lyrics`. A single object with a song field (`lyrics`, `style`,
`maqam`, `mood`, ...) is one song.

Suno manifests keep their original behavior: `original_title` or
`assigned_filename` is the title, `styles` supplies maqam/mood,
`workspace_name` supplies the default poet slug (falling back to `song`), and
`exclude_styles` plus the rest of each Suno prompt are dropped.

## Other notes

- Input order is kept unless titles begin with digits, in which case songs are
  sorted by that number (the same ordering as `suno-to-arabmaqamrock`).
- A record's `poet`/`artist` overrides the default poet in that song's name.
- Output uses the same manifest schema as `suno-to-arabmaqamrock`:
  `base_dir: ".."`, optional `scores`, `defaults` (the `a0.15` recipe), `loras`,
  `songs`.
- `--encoding` controls text input decoding (default `utf-8-sig`).
