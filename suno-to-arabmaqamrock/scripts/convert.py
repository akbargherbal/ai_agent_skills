#!/usr/bin/env python3
"""Convert a Suno workspace manifest into an arabmaqamrock batch manifest.

Lyrics are copied by code, never retyped, so diacritics and Uthmanic marks survive.
"""
import argparse, json, re, sys, unicodedata
from pathlib import Path

HEADER = "///***///"
BUNDLED = Path(__file__).resolve().parent.parent / "references" / "base-prompt.md"
ALIASES = {"hijaz": "Hijaz", "hejaz": "Hijaz", "hijazi": "Hijaz", "kurd": "Kurd", "kurdi": "Kurd",
           "nahawand": "Nahawand", "nahawend": "Nahawand", "nihavend": "Nahawand", "ajam": "Ajam"}


def load_base(path):
    """Return (style tags before the maqam, {maqam: western name}) from base-prompt.md."""
    text = path.read_text(encoding="utf-8")
    block = re.search(r"## Template\s+```text\n(.*?)\n```", text, re.S)
    if not block or ", Maqam " not in block.group(1):
        sys.exit(f"error: no usable '## Template' block in {path}")
    base = block.group(1).split(", Maqam ")[0].strip()
    table = dict(re.findall(r"^\|\s*(\w+)\s*\|\s*`([^`\"]+)`", text, re.M))
    return base, table


def find_maqam(styles, warn, who):
    found = []
    for raw in re.findall(r"(?i)\bmaqam[\s\-]+([A-Za-z]+)", styles):
        name = ALIASES.get(raw.lower(), raw.capitalize())
        if name not in found:
            found.append(name)
    if len(found) > 1:
        warn.append(f"{who}: several maqams {found}; used {found[0]}")
    if not found:
        warn.append(f"{who}: no maqam found; style has none")
    return found[0] if found else None


def find_mood(styles):
    # quoted form (mood: "a, b") or prose form (Mood: a, b.)
    m = re.search(r'(?i)\bmood\s*:\s*(?:"([^"\n]*)"|([^\n.\]]+))', styles)
    return (m.group(1) or m.group(2) or "").strip(" .,") if m else ""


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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--repo", type=Path, help="arabmaqamrock clone; its docs/base-prompt.md wins")
    p.add_argument("--prefix", default="", help="song name prefix, e.g. v0323")
    p.add_argument("--poet", help="song name slug (default: workspace name minus date)")
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--cot", choices=["off", "melody", "full"], default="melody")
    p.add_argument("--score", action="append", default=[], metavar="NAME=PATH[:N,N]",
                   help="score alias; applies to all songs, or only the listed track numbers")
    a = p.parse_args()

    live = a.repo / "docs" / "base-prompt.md" if a.repo else None
    base_path = live if live and live.is_file() else BUNDLED
    base, western = load_base(base_path)

    data = json.loads(a.input.read_text(encoding="utf-8-sig"))
    tracks = data.get("tracks")
    if not tracks:
        sys.exit("error: input has no 'tracks' list")

    warn, unique = [], {}
    for i, t in enumerate(tracks):
        title = t.get("original_title") or t.get("assigned_filename") or f"track{i + 1}"
        if not (t.get("lyrics") or "").strip():
            warn.append(f"{title}: empty lyrics, skipped")
            continue
        unique.setdefault((title, t["lyrics"], t.get("styles") or ""), None)

    def number(title):
        m = re.match(r"\s*(\d+)", title)
        return int(m.group(1)) if m else None

    items = sorted(unique, key=lambda k: (number(k[0]) is None, number(k[0]) or 0))
    titles = [k[0] for k in items]
    for dup in sorted({x for x in titles if titles.count(x) > 1}):
        warn.append(f"{dup}: {titles.count(dup)} different lyric/style versions, all kept")

    scores, assign = {}, []
    for spec in a.score:
        name, sep, rest = spec.partition("=")
        m = re.fullmatch(r"(.*?)(?::([\d,]+))?", rest)
        if not sep or not name or not m.group(1):
            sys.exit(f"error: --score needs NAME=PATH, got {spec!r}")
        scores[name] = m.group(1)
        assign.append((name, {int(x) for x in m.group(2).split(",")} if m.group(2) else None))
    if scores and a.cot == "off":
        sys.exit("error: a score requires --cot melody or full")

    poet = a.poet or slug(re.sub(r"[_\-\s]*\d{6,8}$", "", data.get("workspace_name", "song")))
    songs, names, report = [], set(), []
    for i, (title, src, styles) in enumerate(items, 1):
        num = number(title) or i
        maqam = find_maqam(styles, warn, title)
        style = base
        if maqam:
            style += f", Maqam {maqam}"
            if maqam in western:
                style += f", {western[maqam]}"
            else:
                warn.append(f"{title}: maqam {maqam} not in base-prompt table; no Western name added")
            tagged = {ALIASES[w.lower()] for tag in re.findall(r"^\[[^\]\n]*\]", src, re.M)
                      for w in re.findall(r"[A-Za-z]+", tag) if w.lower() in ALIASES}
            if tagged - {maqam}:
                warn.append(f"{title}: lyric tags mention {sorted(tagged)} but style says {maqam}")
        mood = find_mood(styles)
        if mood:
            style += f', mood: "{mood}"'
        name = stem = "_".join(x for x in (a.prefix, slug(maqam or "nomaqam"), poet, f"{num:02d}") if x)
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
    manifest["defaults"] = {"repeat": a.repeat, "lora": "a015", "cot": a.cot, "quantile": 0.95,
                            "guidance_scale": 1.5, "lora_ar_scale": 0.75, "lora_nar_scale": 1.0,
                            "trigger": True}
    manifest["loras"] = {"a015": {k: f"loras/blend/a0.15/v3instr_a0.15_{k}.safetensors" for k in ("ar", "nar")}}
    manifest["songs"] = songs
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"{len(tracks)} tracks -> {len(songs)} songs -> {a.output}  (base prompt: {base_path})")
    for x in songs:
        print(f"  {x['name']}: {x['style'][len(base) + 2:]}")
    print(f"\nWARNINGS ({len(warn)})", *warn, sep="\n  ")
    print(f"\nLYRIC CHECKS ({len(report)})", *report, sep="\n  ")


if __name__ == "__main__":
    main()
