#!/usr/bin/env python3
"""Build an arabmaqamrock batch manifest from songs in almost any input shape.

Lyrics are copied by code, never retyped, so diacritics and Uthmanic marks survive.

Accepted inputs:
  JSON / JSONL  Suno workspace manifests, lists of records, title -> lyrics maps,
                arbitrary single objects, or a table exported with orient="records"
  CSV / TSV     table with header row
  XLSX / XLSM   first worksheet (or --sheet); legacy .xls uses pandas+xlrd if present
  plain text    one lyric sheet, or multiple songs via Markdown headings,
                --- / === / *** separators, or metadata lines

Output has the same schema as suno-to-arabmaqamrock: base_dir, optional scores,
defaults, loras, songs.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import posixpath
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

HEADER = "///***///"
BUNDLED = Path(__file__).resolve().parent.parent / "references" / "base-prompt.md"
ALIASES = {
    "hijaz": "Hijaz",
    "hejaz": "Hijaz",
    "hijazi": "Hijaz",
    "kurd": "Kurd",
    "kurdi": "Kurd",
    "nahawand": "Nahawand",
    "nahawend": "Nahawand",
    "nihavend": "Nahawand",
    "ajam": "Ajam",
}

FIELD_ALIASES = {
    "title": (
        "title", "original_title", "assigned_filename", "name", "song",
        "song_name", "track", "track_title", "poem", "poem_title",
    ),
    "lyrics": (
        "lyrics", "lyric", "lyrics_text", "text", "words", "poem_text",
        "verse", "verses", "body", "arabic_lyrics", "full_lyrics", "content",
    ),
    "lyrics_file": ("lyrics_file", "lyrics_path", "lyrics_txt_file"),
    "styles": (
        "styles", "style", "style_prompt", "prompt", "caption", "tags",
        "suno_style", "genre", "description",
    ),
    "maqam": ("maqam", "makam", "maqam_name"),
    "mood": ("mood", "moods", "emotion", "emotions", "vibe"),
    "poet": ("poet", "artist", "author", "singer", "performer", "poet_name"),
}

META_KEYS = {
    "title": "title", "name": "title", "song": "title", "song_title": "title",
    "maqam": "maqam", "makam": "maqam",
    "mood": "mood", "moods": "mood",
    "poet": "poet", "artist": "poet", "author": "poet",
    "style": "styles", "styles": "styles", "prompt": "styles",
    "caption": "styles",
}
META_LINE_RE = re.compile(
    r"^\s*(title|name|song|song_title|maqam|makam|mood|moods|poet|artist|"
    r"author|style|styles|prompt|caption)\s*[:：]\s*(.*?)\s*$",
    re.I,
)
HEADING_RE = re.compile(r"^\s*(#{1,2})\s+(.+?)\s*#*\s*$")
SEP_RE = re.compile(r"^\s*(?:-{3,}|={3,}|\*{3,})\s*$")


def norm_key(key):
    return re.sub(r"[^\w]+", "_", str(key).strip().lower()).strip("_")


def _empty_scalar(value):
    if value is None:
        return True
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return True
    if isinstance(value, str) and value == "":
        return True
    if isinstance(value, (list, tuple, dict)) and not value:
        return True
    return False


def as_text(value, joiner):
    if _empty_scalar(value):
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        parts = [as_text(x, joiner) for x in value]
        return joiner.join(p for p in parts if p)
    if isinstance(value, dict):
        for key in ("text", "lyrics", "lyric", "value", "content"):
            if key in value:
                return as_text(value[key], joiner)
        return ""
    return str(value)


def as_lyrics(value):
    return as_text(value, "\n")


def as_field(value):
    return as_text(value, ", ")


def norm_obj(raw):
    out = {}
    for key, value in raw.items():
        nk = norm_key(key)
        if nk and nk not in out:
            out[nk] = value
    return out


def pick_field(raw, field, colmap):
    keys = []
    if colmap.get(field):
        keys.append(norm_key(colmap[field]))
    keys.extend(FIELD_ALIASES[field])
    for key in keys:
        if key in raw and not _empty_scalar(raw[key]):
            return raw[key]
    return None


def read_text(path, encoding):
    try:
        return Path(path).read_text(encoding=encoding)
    except UnicodeDecodeError as exc:
        raise SystemExit(f"error: cannot decode {path} as {encoding}: {exc}")
    except OSError as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")


# ---------------------------------------------------------------- XLSX reader

def _local(tag):
    return str(tag).rsplit("}", 1)[-1]


def _attr(el, name):
    for key, value in el.attrib.items():
        if key == name or key.endswith("}" + name):
            return value
    return None


def _iter_local(el, name):
    return (item for item in el.iter() if _local(item.tag) == name)


def _children_local(el, name):
    return [item for item in el if _local(item.tag) == name]


def _xlsx_text(el):
    parts = []

    def walk(node):
        if _local(node.tag) == "rPh":
            return
        if _local(node.tag) == "t":
            parts.append(node.text or "")
        for child in node:
            walk(child)

    walk(el)
    return "".join(parts)


def _col_index(ref):
    match = re.match(r"([A-Za-z]+)", ref or "")
    if not match:
        return 0
    index = 0
    for ch in match.group(1).upper():
        index = index * 26 + (ord(ch) - 64)
    return index - 1


def _select_sheet(sheets, wanted):
    if not sheets:
        raise SystemExit("error: workbook has no worksheets")
    if wanted is None:
        return sheets[0]
    text = str(wanted)
    if text.isdigit():
        number = int(text)
        if 1 <= number <= len(sheets):
            return sheets[number - 1]
        raise SystemExit(
            f"error: sheet index {number} out of range; workbook has {len(sheets)} sheet(s)"
        )
    for name, path in sheets:
        if name == text:
            return name, path
    matches = [(n, p) for n, p in sheets if n.lower() == text.lower()]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(
        f"error: sheet {text!r} not found; sheets: {[n for n, _ in sheets]}"
    )


def _xlsx_records(zf, sheet_path, shared):
    root = ET.fromstring(zf.read(sheet_path))
    grid = {}
    max_col = -1
    for row in _iter_local(root, "row"):
        row_ref = _attr(row, "r")
        if row_ref and row_ref.isdigit():
            row_idx = int(row_ref) - 1
        else:
            row_idx = max(grid) + 1 if grid else 0
        cells = {}
        next_col = 0
        for cell in _children_local(row, "c"):
            ref = _attr(cell, "r")
            col = _col_index(ref) if ref else next_col
            next_col = col + 1
            cell_type = _attr(cell, "t")
            if cell_type == "inlineStr":
                inline = next(_iter_local(cell, "is"), None)
                value = _xlsx_text(inline) if inline is not None else ""
            else:
                v_el = next(_iter_local(cell, "v"), None)
                raw = v_el.text if v_el is not None and v_el.text is not None else ""
                if cell_type == "s":
                    try:
                        value = shared[int(raw)]
                    except (ValueError, IndexError):
                        value = raw
                elif cell_type == "b":
                    value = "TRUE" if raw.strip() in ("1", "true", "TRUE") else "FALSE"
                else:
                    value = raw
            cells[col] = value
            max_col = max(max_col, col)
        if any(str(v).strip() for v in cells.values()):
            grid[row_idx] = cells
    if not grid:
        return []
    max_col = max(max_col, max((max(c) for c in grid.values()), default=-1))
    row_idxs = sorted(grid)
    first = row_idxs[0]
    headers = []
    for col in range(max_col + 1):
        header = str(grid[first].get(col, "")).strip()
        headers.append(header or f"column{col + 1}")
    seen = {}
    for i, header in enumerate(headers):
        if header in seen:
            seen[header] += 1
            headers[i] = f"{header}_{seen[header]}"
        else:
            seen[header] = 1
    records = []
    for row_idx in row_idxs[1:]:
        cells = grid[row_idx]
        record = {
            headers[col]: str(cells.get(col, "")) for col in range(max_col + 1)
        }
        if any(value.strip() for value in record.values()):
            records.append(record)
    return records


def load_xlsx(path, sheet):
    try:
        with zipfile.ZipFile(path) as zf:
            names = {name.lower(): name for name in zf.namelist()}
            if "xl/workbook.xml" not in names:
                raise SystemExit(f"error: not a valid .xlsx workbook: {path}")
            workbook = ET.fromstring(zf.read(names["xl/workbook.xml"]))
            rels_path = names.get("xl/_rels/workbook.xml.rels")
            if rels_path is None:
                raise SystemExit(f"error: workbook has no relationships: {path}")
            rels_root = ET.fromstring(zf.read(rels_path))
            rels = {}
            for rel in _iter_local(rels_root, "Relationship"):
                rel_id = _attr(rel, "Id")
                target = _attr(rel, "Target")
                if rel_id and target:
                    rels[rel_id] = target
            sheets = []
            for item in _iter_local(workbook, "sheet"):
                name = _attr(item, "name") or f"Sheet{len(sheets) + 1}"
                rel_id = _attr(item, "id")
                target = rels.get(rel_id)
                if not target:
                    continue
                sheet_path = (
                    target.lstrip("/")
                    if target.startswith("/")
                    else posixpath.normpath(f"xl/{target}")
                )
                sheets.append((name, sheet_path))
            chosen = _select_sheet(sheets, sheet)
            sheet_path = chosen[1]
            if sheet_path.lower() not in names:
                raise SystemExit(f"error: worksheet missing from archive: {sheet_path}")
            shared = []
            shared_path = names.get("xl/sharedstrings.xml")
            if shared_path:
                shared_root = ET.fromstring(zf.read(shared_path))
                shared = [_xlsx_text(si) for si in _iter_local(shared_root, "si")]
            return _xlsx_records(zf, names[sheet_path.lower()], shared)
    except zipfile.BadZipFile:
        raise SystemExit(f"error: not a valid .xlsx (zip) file: {path}")
    except ET.ParseError as exc:
        raise SystemExit(f"error: cannot parse workbook XML in {path}: {exc}")


def load_xls(path, sheet):
    try:
        import pandas as pd
    except ImportError:
        raise SystemExit(
            "error: reading legacy .xls needs pandas + xlrd; "
            "save the workbook as .xlsx or CSV instead"
        )
    sheet_arg = sheet
    if isinstance(sheet_arg, str) and sheet_arg.isdigit():
        sheet_arg = int(sheet_arg)
    if sheet_arg is None:
        sheet_arg = 0
    try:
        frame = pd.read_excel(path, sheet_name=sheet_arg, dtype=str).fillna("")
    except Exception as exc:
        raise SystemExit(f"error: cannot read {path} (needs xlrd for .xls): {exc}")
    return [{str(k): v for k, v in row.items()} for row in frame.to_dict(orient="records")]


# ------------------------------------------------------------ structured input

def _meta_from(data):
    meta = {}
    if isinstance(data, dict):
        for key, value in data.items():
            nk = norm_key(key)
            if nk in ("workspace_name", "collection", "poet", "author") and isinstance(value, str) and value.strip():
                meta[nk] = value
    return meta


def _looks_like_song(data):
    keys = {norm_key(key) for key in data}
    for field in ("lyrics", "lyrics_file", "styles", "maqam", "mood"):
        if keys & set(FIELD_ALIASES[field]):
            return True
    return False


def extract_json(data):
    def find(node, depth=0):
        if isinstance(node, list):
            return node, {}
        if isinstance(node, dict):
            for list_key in ("tracks", "songs", "records", "items", "rows"):
                if isinstance(node.get(list_key), list):
                    meta = _meta_from(node)
                    if list_key == "tracks" and not meta.get("workspace_name"):
                        meta["workspace_name"] = "song"
                    return node[list_key], meta
            if depth < 2:
                for wrapper in ("data", "result", "results", "payload"):
                    if isinstance(node.get(wrapper), (dict, list)):
                        rows, meta = find(node[wrapper], depth + 1)
                        if rows is not None:
                            combined = dict(meta)
                            combined.update(_meta_from(node))
                            return rows, combined
            if _looks_like_song(node):
                return [node], {}
            rows = []
            meta = {}
            ok = True
            reserved = {
                "workspace_name", "collection", "poet", "author", "version",
                "defaults", "loras", "scores", "base_dir", "name", "description",
            }
            for key, value in node.items():
                nk = norm_key(key)
                if nk in ("workspace_name", "collection", "poet", "author") and isinstance(value, str) and value.strip():
                    meta[nk] = value
                    continue
                if nk in reserved:
                    continue
                if isinstance(value, str):
                    rows.append({"title": str(key), "lyrics": value})
                elif isinstance(value, list) and all(isinstance(x, str) for x in value):
                    rows.append({"title": str(key), "lyrics": "\n".join(value)})
                elif isinstance(value, dict):
                    record = dict(value)
                    raw_norm = norm_obj(record)
                    has_title = any(
                        not _empty_scalar(raw_norm.get(alias))
                        for alias in FIELD_ALIASES["title"]
                    )
                    if not has_title:
                        record["title"] = str(key)
                    rows.append(record)
                else:
                    ok = False
                    break
            if ok and rows:
                return rows, meta
        return None, {}

    rows, meta = find(data)
    if rows is None:
        raise SystemExit("error: could not find songs/records in JSON input")
    return rows, meta


def load_json(text, source):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        rows = []
        try:
            for lineno, line in enumerate(text.splitlines(), 1):
                if line.strip():
                    item = json.loads(line)
                    if isinstance(item, dict):
                        rows.append(item)
                    elif isinstance(item, str):
                        rows.append({"lyrics": item})
                    else:
                        raise ValueError("JSONL line is not an object")
            if rows:
                return rows, {}
        except Exception:
            pass
        raise SystemExit(f"error: invalid JSON in {source}: {exc}")
    return extract_json(data)


def load_jsonl(text, source):
    rows = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"error: invalid JSONL in {source} line {lineno}: {exc}")
        if isinstance(item, dict):
            rows.append(item)
        elif isinstance(item, str):
            rows.append({"lyrics": item})
        else:
            raise SystemExit(f"error: JSONL line {lineno} in {source} is not an object")
    return rows, {}


def load_csv(text, path, delimiter=None):
    if not text.strip():
        return []
    if delimiter is None:
        try:
            dialect = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = "\t" if path.suffix.lower() in (".tsv", ".tab") else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    rows = []
    for record in reader:
        cleaned = {
            str(k): ("" if v is None else v)
            for k, v in record.items()
            if k is not None
        }
        if any(value.strip() for value in cleaned.values()):
            rows.append(cleaned)
    return rows


# --------------------------------------------------------------- plain text

def _has_nonmeta_content(lines):
    for line in lines:
        if line.strip() and not META_LINE_RE.match(line):
            return True
    return False


def parse_plain_text(text, fallback_title):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    chunks = []
    headings = [
        (i, match.group(2).strip())
        for i, line in enumerate(lines)
        if (match := HEADING_RE.match(line))
    ]
    if headings:
        preamble = lines[: headings[0][0]]
        if any(line.strip() for line in preamble):
            chunks.append((None, preamble))
        for idx, (pos, title) in enumerate(headings):
            end = headings[idx + 1][0] if idx + 1 < len(headings) else len(lines)
            chunks.append((title, lines[pos + 1:end]))
    else:
        separators = [i for i, line in enumerate(lines) if SEP_RE.match(line)]
        if separators:
            start = 0
            for pos in separators:
                chunks.append((None, lines[start:pos]))
                start = pos + 1
            chunks.append((None, lines[start:]))
        else:
            title_starts = [
                i for i, line in enumerate(lines)
                if (match := META_LINE_RE.match(line))
                and META_KEYS.get(norm_key(match.group(1))) == "title"
                and match.group(2).strip()
                and (i == 0 or not lines[i - 1].strip())
            ]
            if len(title_starts) > 1:
                preamble = lines[: title_starts[0]]
                if any(line.strip() for line in preamble):
                    chunks.append((None, preamble))
                for idx, start in enumerate(title_starts):
                    end = title_starts[idx + 1] if idx + 1 < len(title_starts) else len(lines)
                    chunks.append((None, lines[start:end]))
            else:
                chunks = [(None, lines)]

    merged = []
    pending = []
    for heading, chunk_lines in chunks:
        if heading is None and not _has_nonmeta_content(chunk_lines):
            if any(line.strip() for line in chunk_lines):
                pending.extend(chunk_lines)
            continue
        if pending:
            chunk_lines = pending + [""] + chunk_lines
            pending = []
        merged.append((heading, chunk_lines))

    records = []
    for idx, (heading, chunk_lines) in enumerate(merged, 1):
        meta = {}
        i = 0
        while i < len(chunk_lines):
            line = chunk_lines[i]
            if not line.strip():
                i += 1
                continue
            match = META_LINE_RE.match(line)
            kind = META_KEYS.get(norm_key(match.group(1))) if match else None
            if kind:
                value = match.group(2).strip()
                if kind == "styles":
                    meta["styles"] = (
                        f"{meta['styles']}, {value}" if meta.get("styles") else value
                    )
                else:
                    meta[kind] = value
                i += 1
                continue
            break
        lyric_lines = chunk_lines[i:]
        while lyric_lines and (not lyric_lines[0].strip() or SEP_RE.match(lyric_lines[0])):
            lyric_lines.pop(0)
        while lyric_lines and (not lyric_lines[-1].strip() or SEP_RE.match(lyric_lines[-1])):
            lyric_lines.pop()
        lyrics = "\n".join(lyric_lines)
        if not lyrics.strip():
            continue
        title = meta.get("title") or heading or (
            fallback_title if len(merged) == 1 else f"{fallback_title}_{idx:02d}"
        )
        records.append({
            "title": title,
            "lyrics": lyrics,
            "styles": meta.get("styles", ""),
            "maqam": meta.get("maqam", ""),
            "mood": meta.get("mood", ""),
            "poet": meta.get("poet", ""),
        })
    return records, {}


def detect_format(path, requested, encoding):
    if requested != "auto":
        return requested
    ext = path.suffix.lower()
    known = {
        ".json": "json",
        ".jsonl": "jsonl",
        ".ndjson": "jsonl",
        ".csv": "csv",
        ".tsv": "tsv",
        ".tab": "tsv",
        ".xlsx": "xlsx",
        ".xlsm": "xlsx",
        ".xls": "xls",
        ".txt": "text",
        ".text": "text",
        ".md": "text",
        ".markdown": "text",
    }
    if ext in known:
        return known[ext]
    if zipfile.is_zipfile(path):
        return "xlsx"
    text = read_text(path, encoding)
    stripped = text.lstrip()
    if stripped.startswith(("{", "[")):
        return "json"
    first = stripped.splitlines()[0] if stripped else ""
    if any(sep in first for sep in (",", "\t", ";", "|")):
        lower = first.lower()
        if any(word in lower for word in ("lyric", "text", "style", "maqam", "mood", "title", "song", "poem")):
            return "csv"
    return "text"


def load_input(path, fmt, encoding, sheet):
    if fmt == "xlsx":
        return load_xlsx(path, sheet), {}
    if fmt == "xls":
        return load_xls(path, sheet), {}
    text = read_text(path, encoding)
    if fmt == "json":
        return load_json(text, path)
    if fmt == "jsonl":
        return load_jsonl(text, path)
    if fmt == "csv":
        return load_csv(text, path), {}
    if fmt == "tsv":
        return load_csv(text, path, delimiter="\t"), {}
    if fmt == "text":
        return parse_plain_text(text, path.stem)
    raise SystemExit(f"error: unsupported format: {fmt}")


# ------------------------------------------------------------- manifest logic

def load_base(path):
    """Return (style tags before the maqam, {maqam: western name}) from base-prompt.md."""
    text = path.read_text(encoding="utf-8")
    block = re.search(r"## Template\s+```text\n(.*?)\n```", text, re.S)
    if not block or ", Maqam " not in block.group(1):
        sys.exit(f"error: no usable '## Template' block in {path}")
    base = block.group(1).split(", Maqam ")[0].strip()
    table = dict(re.findall(r"^\|\s*(\w+)\s*\|\s*`([^`\"]+)`", text, re.M))
    return base, table


def canonical_maqam(raw, extra_known):
    text = raw.strip().strip("\"' ")
    match = re.match(r"(?i)^maqam[\s\-]+(.+)$", text)
    if match:
        text = match.group(1).strip()
    if not text:
        return None
    key = text.lower()
    if key in ALIASES:
        return ALIASES[key]
    for name in extra_known:
        if key == name.lower():
            return name
    for word in re.findall(r"[A-Za-z]+", text):
        if word.lower() in ALIASES:
            return ALIASES[word.lower()]
    for name in extra_known:
        if re.search(rf"(?i)\b{re.escape(name)}\b", text):
            return name
    words = re.findall(r"[A-Za-z]+", text)
    return words[0].capitalize() if words else text.capitalize()


def find_maqam(styles, maqam_hint, warn, who, extra_known, fallback=None):
    found = []
    if maqam_hint.strip():
        name = canonical_maqam(maqam_hint, extra_known)
        if name:
            found.append(name)
    else:
        for raw in re.findall(r"(?i)\bmaqam[\s\-]+([A-Za-z]+)", styles):
            match = next((n for n in extra_known if n.lower() == raw.lower()), None)
            name = match or ALIASES.get(raw.lower()) or raw.capitalize()
            if name not in found:
                found.append(name)
        if not found:
            for word in re.findall(r"[A-Za-z]+", styles):
                name = ALIASES.get(word.lower())
                if name and name not in found:
                    found.append(name)
        if not found and fallback and fallback.strip():
            name = canonical_maqam(fallback, extra_known)
            if name:
                found.append(name)
    if len(found) > 1:
        warn.append(f"{who}: several maqams {found}; used {found[0]}")
    if not found:
        warn.append(f"{who}: no maqam found; style has none")
    return found[0] if found else None


def find_mood(styles, mood_hint, fallback=None):
    if mood_hint.strip():
        return mood_hint.strip().strip('"').strip(" .,")
    match = re.search(r'(?i)\bmood\s*:\s*(?:"([^"\n]*)"|([^\n.\]]+))', styles)
    if match:
        return (match.group(1) or match.group(2) or "").strip(" .,")
    if fallback and fallback.strip():
        return fallback.strip().strip('"').strip(" .,")
    return ""


def make_lyrics(src):
    body = src.rstrip()
    if not body.startswith(HEADER):
        body = HEADER + "\n" + body
    lines = body.split("\n")
    if re.fullmatch(r"\s*\[\s*end\s*\]\s*", lines[-1], re.I):
        body = "\n".join(lines[:-1]).rstrip()
    return body + "\n[End]"


def lint(lyrics):
    """Mechanical signs of encoding glitches / slips. Reports only; never edits."""
    out = []
    for n, line in enumerate(lyrics.split("\n"), 1):
        hits = []
        for c in line:
            o = ord(c)
            if c == "\ufffd" or (unicodedata.category(c) in ("Cc", "Cf", "Co", "Cn") and c not in "\r\t"):
                hits.append(f"invisible/broken char U+{o:04X}")
            elif 0xFB50 <= o <= 0xFDFF and o not in (0xFD3E, 0xFD3F, 0xFDF2, 0xFDFA, 0xFDFD) or 0xFE70 <= o <= 0xFEFC:
                hits.append(f"presentation-form char U+{o:04X}")
            elif c in "کیہەۀ":
                hits.append(f"non-Arabic look-alike U+{o:04X}")
        if re.search(r"[ØÙÃÂ]", line):
            hits.append("looks like mojibake")
        if not line.lstrip().startswith("["):
            if re.search(r"[A-Za-z0-9]", line) and re.search(r"[\u0621-\u064A]", line):
                hits.append("Latin letters/digits mixed into Arabic")
            if re.search(r"([\u064B-\u0650\u0652])\1|\u0651\u0651", line):
                hits.append("doubled diacritic")
            if re.search(r"(^|\s)[\u064B-\u0652]", line):
                hits.append("diacritic with no letter")
            if re.search(r"[\u0629\u0649][\u064B-\u0652]*[\u0621-\u063A\u0641-\u064A]", line):
                hits.append("ta marbuta / alef maqsura inside a word")
            if re.search(r"([\u0621-\u063A\u0641-\u064A])\1\1", line):
                hits.append("letter repeated 3+ times")
        out += [f"line {n}: {h}: {line}" for h in dict.fromkeys(hits)]
    return out


def slug(s):
    return re.sub(r"[^\w]+", "_", s).strip("_").lower()


def number(title):
    match = re.match(r"\s*(\d+)", title)
    return int(match.group(1)) if match else None


def validate_colmap(raw_rows, colmap):
    dict_rows = [r for r in raw_rows if isinstance(r, dict)]
    if not dict_rows:
        return
    headers = []
    seen = set()
    for row in dict_rows[:20]:
        for key in row:
            nk = norm_key(key)
            if nk not in seen:
                seen.add(nk)
                headers.append(nk)
    for field, column in colmap.items():
        if column and norm_key(column) not in seen:
            raise SystemExit(
                f"error: --{field}-col {column!r} not found in input; "
                f"available columns/keys: {', '.join(headers) or '(none)'}"
            )


def build_records(raw_rows, colmap, base_dir, encoding):
    records = []
    for index, raw in enumerate(raw_rows, 1):
        if isinstance(raw, str):
            raw = {"lyrics": raw}
        if not isinstance(raw, dict):
            raise SystemExit(f"error: record {index} is not an object/row")
        row = norm_obj(raw)
        title = as_text(pick_field(row, "title", colmap), " ").strip()
        if not title:
            title = f"track{index}"
        lyrics = as_lyrics(pick_field(row, "lyrics", colmap))
        if not lyrics.strip():
            lyrics_file = as_text(pick_field(row, "lyrics_file", colmap), " ").strip()
            if lyrics_file:
                path = Path(lyrics_file)
                if not path.is_absolute():
                    path = base_dir / path
                if not path.is_file():
                    raise SystemExit(f"error: lyrics_file not found: {path}")
                lyrics = read_text(path, encoding)
        styles = as_field(pick_field(row, "styles", colmap))
        maqam = as_text(pick_field(row, "maqam", colmap), " ").strip()
        mood = as_text(pick_field(row, "mood", colmap), " ").strip()
        poet = as_text(pick_field(row, "poet", colmap), " ").strip()
        records.append({
            "title": title,
            "lyrics": lyrics,
            "styles": styles,
            "maqam_hint": maqam,
            "mood_hint": mood,
            "poet_hint": poet,
        })
    return records


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--repo", type=Path, help="arabmaqamrock clone; its docs/base-prompt.md wins")
    parser.add_argument("--prefix", default="", help="song name prefix, e.g. v0323")
    parser.add_argument("--poet", help="default song name slug (default: workspace/collection/file name minus date)")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--cot", choices=["off", "melody", "full"], default="melody")
    parser.add_argument("--score", action="append", default=[], metavar="NAME=PATH[:N,N]",
                        help="score alias; applies to all songs, or only the listed track numbers")
    parser.add_argument("--maqam", help="fallback maqam for records without one")
    parser.add_argument("--mood", help="fallback mood for records without one")
    parser.add_argument("--title-col", metavar="NAME", help="input column/key for title")
    parser.add_argument("--lyrics-col", metavar="NAME", help="input column/key for lyrics")
    parser.add_argument("--style-col", metavar="NAME", help="input column/key for style/prompt text")
    parser.add_argument("--maqam-col", metavar="NAME", help="input column/key for maqam")
    parser.add_argument("--mood-col", metavar="NAME", help="input column/key for mood")
    parser.add_argument("--poet-col", metavar="NAME", help="input column/key for poet/artist")
    parser.add_argument("--sheet", help="Excel sheet name or 1-based index (default: first sheet)")
    parser.add_argument("--format", choices=["auto", "json", "jsonl", "csv", "tsv", "xlsx", "xls", "text"],
                        default="auto", help="input format (default: infer from extension/content)")
    parser.add_argument("--encoding", default="utf-8-sig",
                        help="text encoding for CSV/JSON/text (default: utf-8-sig)")
    args = parser.parse_args()

    if not args.input.is_file():
        sys.exit(f"error: input not found: {args.input}")
    fmt = detect_format(args.input, args.format, args.encoding)
    raw_rows, meta = load_input(args.input, fmt, args.encoding, args.sheet)
    if not raw_rows:
        sys.exit("error: input has no song records")

    colmap = {
        "title": args.title_col,
        "lyrics": args.lyrics_col,
        "styles": args.style_col,
        "maqam": args.maqam_col,
        "mood": args.mood_col,
        "poet": args.poet_col,
    }
    validate_colmap(raw_rows, colmap)

    lyrics_keys = set(FIELD_ALIASES["lyrics"]) | set(FIELD_ALIASES["lyrics_file"])
    if args.lyrics_col:
        lyrics_keys.add(norm_key(args.lyrics_col))
    has_lyrics_field = any(
        isinstance(raw, str)
        or (
            isinstance(raw, dict)
            and any(key in norm_obj(raw) for key in lyrics_keys)
        )
        for raw in raw_rows
    )
    if not has_lyrics_field:
        keys = sorted({
            norm_key(key)
            for raw in raw_rows if isinstance(raw, dict)
            for key in raw
        })
        sys.exit(
            "error: no lyrics field found in input; "
            f"available columns/keys: {', '.join(keys) or '(none)'}; "
            "use --lyrics-col or rename a field to lyrics"
        )

    records = build_records(raw_rows, colmap, args.input.parent, args.encoding)

    live = args.repo / "docs" / "base-prompt.md" if args.repo else None
    base_path = live if live and live.is_file() else BUNDLED
    base, western = load_base(base_path)

    warn, unique = [], {}
    for rec in records:
        title = rec["title"]
        if not (rec["lyrics"] or "").strip():
            warn.append(f"{title}: empty lyrics, skipped")
            continue
        key = (
            title, rec["lyrics"], rec["styles"],
            rec["maqam_hint"], rec["mood_hint"], rec["poet_hint"],
        )
        unique.setdefault(key, None)

    items = sorted(unique, key=lambda k: (number(k[0]) is None, number(k[0]) or 0))
    titles = [k[0] for k in items]
    for dup in sorted({x for x in titles if titles.count(x) > 1}):
        warn.append(f"{dup}: {titles.count(dup)} different lyric/style versions, all kept")

    scores, assign = {}, []
    for spec in args.score:
        name, sep, rest = spec.partition("=")
        match = re.fullmatch(r"(.*?)(?::([\d,]+))?", rest)
        if not sep or not name or not match.group(1):
            sys.exit(f"error: --score needs NAME=PATH, got {spec!r}")
        scores[name] = match.group(1)
        assign.append((
            name,
            {int(x) for x in match.group(2).split(",")} if match.group(2) else None,
        ))
    if scores and args.cot == "off":
        sys.exit("error: a score requires --cot melody or full")

    meta_name = (
        meta.get("workspace_name") or meta.get("collection")
        or meta.get("poet") or meta.get("author") or args.input.stem
    )
    default_poet = args.poet or slug(re.sub(r"[_\-\s]*\d{6,8}$", "", meta_name))
    extra_known = list(western.keys())
    songs, names, report = [], set(), []

    for i, (title, src, styles, maqam_hint, mood_hint, poet_hint) in enumerate(items, 1):
        num = number(title) or i
        maqam = find_maqam(styles, maqam_hint, warn, title, extra_known, args.maqam)
        style = base
        if maqam:
            style += f", Maqam {maqam}"
            if maqam in western:
                style += f", {western[maqam]}"
            else:
                warn.append(f"{title}: maqam {maqam} not in base-prompt table; no Western name added")
            tagged = {
                ALIASES[w.lower()]
                for tag in re.findall(r"^\[[^\]\n]*\]", src, re.M)
                for w in re.findall(r"[A-Za-z]+", tag)
                if w.lower() in ALIASES
            }
            if tagged - {maqam}:
                warn.append(f"{title}: lyric tags mention {sorted(tagged)} but style says {maqam}")
        mood = find_mood(styles, mood_hint, args.mood)
        if mood:
            style += f', mood: "{mood}"'
        poet = slug(poet_hint) if poet_hint else default_poet
        if not poet:
            poet = default_poet
        name = stem = "_".join(
            x for x in (args.prefix, slug(maqam or "nomaqam"), poet, f"{num:02d}") if x
        )
        k = 2
        while name in names:
            name, k = f"{stem}_{k}", k + 1
        names.add(name)
        lyrics = make_lyrics(src)
        assert src.rstrip() in lyrics or re.search(r"\[\s*end\s*\]\s*$", src, re.I), title
        song = {"name": name, "style": style, "lyrics": lyrics}
        hit = [n for n, nums in assign if nums is None or num in nums]
        if len(hit) > 1:
            sys.exit(f"error: track {num} matches several scores: {hit}")
        if hit:
            song["score"] = hit[0]
        songs.append(song)
        report += [f"{name} | {x}" for x in lint(lyrics)]

    manifest = {"base_dir": ".."}
    if scores:
        manifest["scores"] = scores
    manifest["defaults"] = {
        "repeat": args.repeat, "lora": "a015", "cot": args.cot,
        "quantile": 0.95, "guidance_scale": 1.5,
        "lora_ar_scale": 0.75, "lora_nar_scale": 1.0, "trigger": True,
    }
    manifest["loras"] = {
        "a015": {
            k: f"loras/blend/a0.15/v3instr_a0.15_{k}.safetensors"
            for k in ("ar", "nar")
        }
    }
    manifest["songs"] = songs
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"{len(records)} tracks -> {len(songs)} songs -> {args.output}  "
        f"(base prompt: {base_path})"
    )
    for song in songs:
        print(f"  {song['name']}: {song['style'][len(base) + 2:]}")
    print(f"\nWARNINGS ({len(warn)})", *warn, sep="\n  ")
    print(f"\nLYRIC CHECKS ({len(report)})", *report, sep="\n  ")


if __name__ == "__main__":
    main()
