#!/usr/bin/env python3
"""scan | baseline | build | validate — the Arabic text is copied, never retyped."""
import argparse, ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKS = "\u064B-\u065F\u0670\u06D6-\u06ED\u0640"
SHADDA, SUKUN, QSUKUN, WASLA, DAGGER = "\u0651", "\u0652", "\u06E1", "\u0671", "\u0670"
SCALES = {"Hijaz": "Phrygian Dominant", "Kurd": "Phrygian Mode",
          "Nahawand": "Natural Minor Scale (Aeolian)", "Ajam": "Major Scale (Ionian)"}
PRE = f"(?:[وفبكتأ][{MARKS}]*){{0,2}}"

def bare(w):
    return re.sub(f"[{MARKS}]|[^\u0621-\u064A\u0671]", "", w)

def load_poem(path):
    """Read poem_list with ast, so the file is never executed."""
    for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and node.targets[0].id == "poem_list":
            return ast.literal_eval(node.value)
    sys.exit("poem_list not found")

def is_divine(w):
    return bool(re.fullmatch("[وفبكتأ]{0,2}(يا)?اللهم?", bare(w)))

def lam_rule(w):
    if is_divine(w):
        return w
    m = re.match(f"^({PRE})ا(ل[{MARKS}]*)", w)
    if not m:
        return w
    head, lam, rest = m.group(1), m.group(2), w[m.end():]
    if SHADDA not in lam:  # article lam + doubled lam
        n = re.match(f"ل[{MARKS}]*", rest)
        if not n or SHADDA not in n.group():
            return w
        lam, rest = n.group(), rest[n.end():]
    return head + WASLA + lam + rest.replace(SUKUN, QSUKUN)

def mad_rule(w):
    b = bare(w)
    def after(letter, add, text):
        return re.sub(f"({letter}[\u064B-\u0652]*)", lambda m: m[1] + add, text, count=1)
    if DAGGER in w:
        return w
    if re.fullmatch("[وفبكل]{0,2}(هذا|هذه|هذي|هذان|هذين|هؤلاء|هكذا|هاهنا)", b) and b[-5:] != "هاهنا":
        return after("ه", "ـ" + DAGGER, w)
    if re.fullmatch("[وفبكل]{0,2}(ذلك|ذلكم|ذلكما|كذلك)", b):
        return after("ذ", DAGGER, w)
    if re.fullmatch("[وفبكل]{0,2}(أولئك|أولئكم)", b):
        return after("ل", "ـ" + DAGGER, w.replace("و", "و\u06DF", 1) if "أُو" in w else w)
    # kasra on kaf separates lākin from lakunna
    if re.fullmatch("[وف]?لكن(ه|ها|هم|ي|ني|ك|كم|نا|ما)?", b) and re.search(f"ك[{SHADDA}]*\u0650|كِ|ك{SUKUN}", w):
        return after("ل", "ـ" + DAGGER, w)
    return w

def convert(line):
    out, log = [], []
    for w in line.split():
        new = mad_rule(lam_rule(w))
        if new != w:
            log.append((w, new))
        out.append(new)
    return " ".join(out), log

def bare_letters(word):
    """Letters with no haraka where the reference level of tashkeel needs one."""
    units = re.findall(f"([\u0621-\u064A\u0671])([{MARKS}]*)", word)
    missing = []
    for i, (c, m) in enumerate(units):
        if m or c in "اىآٱ":
            continue
        prev_m = units[i - 1][1] if i else ""
        if c == "و" and ("\u064F" in prev_m or i == len(units) - 1 and i and units[i - 1][0] != "ا"):
            continue
        if c == "ي" and "\u0650" in prev_m:
            continue
        nxt = units[i + 1][1] if i + 1 < len(units) else ""
        if c == "ل" and i and units[i - 1][0] in "اٱل" and SHADDA in nxt:
            continue  # sun letter
        if i + 1 < len(units) and units[i + 1][0] == "ا" and "\u064B" in units[i + 1][1]:
            continue
        missing.append(c)
    return missing

def tanwin_list(poem):
    return [(n, s) for n, (s, _) in enumerate(poem, 1) if re.search("[\u064B-\u064D]", s.split()[-1])]

def scan(poem):
    rep = {"verses": len(poem), "tashkeel_suspects": [], "conversions": [], "tadwir_suspects": [],
           "tanwin_watch": [n for n, _ in tanwin_list(poem)], "rhyme_letters": {}}
    for n, pair in enumerate(poem, 1):
        for side, line in zip(("sadr", "ajuz"), pair):
            for w in line.split():
                if bare_letters(w):
                    rep["tashkeel_suspects"].append([n, side, w, "".join(bare_letters(w))])
            rep["conversions"] += [[n, side, a, b] for a, b in convert(line)[1]]
        if pair[0].rstrip().endswith("ـ") or pair[0].rstrip().endswith("الْ"):
            rep["tadwir_suspects"].append(n)
        r = bare(pair[1].split()[-1])[-1:]
        rep["rhyme_letters"][r] = rep["rhyme_letters"].get(r, 0) + 1
    return rep

def verse_lines(n, poem, plan):
    sadr, ajuz = (convert(x)[0] for x in poem[n - 1])
    for old, new in plan.get("overrides", {}).get(str(n), {}).items():
        if old not in sadr + " " + ajuz:
            sys.exit(f"override for verse {n}: '{old}' not found")
        sadr, ajuz = sadr.replace(old, new), ajuz.replace(old, new)
    # hamza rhyme extension (workflow rule 7)
    if ajuz.endswith("اءُ"):
        ajuz += "و"
    elif ajuz.endswith("اءِ"):
        ajuz = ajuz[:-3] + "آئِي"
    cells = plan.get("cells", {}).get(str(n))
    if not cells:
        return [sadr, ajuz + "..."]
    words = (sadr + " " + ajuz).split()
    if sum(cells) != len(words):
        sys.exit(f"cells of verse {n} sum to {sum(cells)}, verse has {len(words)} words")
    lines, i = [], 0
    for size in cells:
        lines.append(" ".join(words[i:i + size]))
        i += size
    lines[-1] += "..."
    return lines

def build(poem, plan):
    t = json.loads((ROOT / "assets/manifest_template.json").read_text(encoding="utf-8"))
    style_t = plan.get("style_template") or t.pop("style_template")
    t.pop("style_template", None)
    t["songs"] = []
    for i, s in enumerate(plan["sections"], 1):
        blocks = []
        for b in s["blocks"]:
            lines = [b["tag"]]
            for n in b.get("verses", []):
                lines += verse_lines(n, poem, plan)
            blocks.append("\n".join(lines))
        mq = s["maqam"]
        t["songs"].append({
            "name": f"{mq.lower()}_{plan['slug']}_{i:02d}", "maqam": mq, "mood": s["mood"],
            "style": style_t.format(maqam=mq, scale=SCALES[mq], mood=s["mood"]),
            "lyrics": "///***///\n" + "\n\n".join(blocks) + "\n[End]"})
    return t

def baseline(poem, plan):
    rep = scan(poem)
    o = ["# وثيقة التأسيس (Baseline Checkpoint)", "", f"### {plan['poem_title']}", "",
         "## 1. الأقسام والقوس المقامي", "",
         "| القسم | الأبيات | العدد | العنوان | المقام | `mood` | الوحدات المغنّاة |",
         "| :-: | :-: | :-: | :-- | :-: | :-- | :-: |"]
    for i, s in enumerate(plan["sections"], 1):
        a, z = s["range"]
        units = sum(len(b.get("verses", [])) for b in s["blocks"])
        o.append(f"| S{i} | {a}–{z} | {z-a+1} | {s['title']} | {s['maqam']} | `{s['mood']}` | {units} |")
    o += ["", "## 2. التعديلات الإملائية الصوتية", ""]
    o += [f"- البيت {n} ({'صدر' if sd == 'sadr' else 'عجز'}): `{a}` ← `{b}`" for n, sd, a, b in rep["conversions"]] or ["- لا يوجد."]
    o += [f"- البيت {n} (تعديل موضعي): `{a}` ← `{b}`" for n, d in plan.get("overrides", {}).items() for a, b in d.items()]
    o += ["", "## 3. أبيات تحت المراقبة (تنوين في آخر الصدر)", "",
          "تنبيه للاستماع فقط، بلا تعديل استباقي.", "", "| البيت | الصدر |", "| :-: | :-- |"]
    o += [f"| {n} | {s} |" for n, s in tanwin_list(poem)]
    if plan.get("notes"):
        o += ["", "## 4. ملاحظات", ""] + [f"- {x}" for x in plan["notes"]]
    return "\n".join(o) + "\n"

def validate(m, poem=None, plan=None):
    err, warn = [], []
    for s in m["songs"]:
        L, nm = s["lyrics"], s["name"]
        if not L.startswith("///***///\n[Intro |"): err.append(f"{nm}: bad start")
        if not L.endswith("\n[End]"): err.append(f"{nm}: must end with [End]")
        if "ٱللَّ" in L: err.append(f"{nm}: divine name written with alef wasla")
        if s["maqam"] not in SCALES: err.append(f"{nm}: unknown maqam")
        if len(s["mood"].split(",")) > 4: err.append(f"{nm}: more than 4 mood tags")
        tags = re.findall(r"^\[.*\]$", L, re.M)
        for t in tags:
            if re.search(r"\b(hit|crash|slam|smash|surge|intensifying|pulling back|slightly)", t, re.I):
                err.append(f"{nm}: banned word in {t}")
            if t.startswith("[Verse 1") and re.search("distort|overdriv", t, re.I):
                err.append(f"{nm}: distortion in Verse 1")
            if t.startswith("[Outro") and t.count("|") != 2: err.append(f"{nm}: Outro needs 3 slots")
        if sum(s["maqam"] in t for t in tags) != 1:
            warn.append(f"{nm}: maqam should be named in exactly one pivot tag")
    if poem and plan:
        nxt = 1
        for s, song in zip(plan["sections"], m["songs"]):
            a, z = s["range"]
            used = [n for b in s["blocks"] for n in b.get("verses", [])]
            if a != nxt or set(used) != set(range(a, z + 1)):
                err.append(f"{song['name']}: verses missing, foreign or out of order")
            if len(used) < 12: warn.append(f"{song['name']}: only {len(used)} sung units (target 12-14)")
            nxt = z + 1
        if nxt != len(poem) + 1: err.append("plan does not cover the whole poem")
        if m != build(poem, plan): err.append("manifest differs from poem+plan (hand edited?)")
    return err, warn

def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["scan", "baseline", "build", "validate"])
    p.add_argument("--poem"); p.add_argument("--plan"); p.add_argument("--manifest"); p.add_argument("--out")
    a = p.parse_args()
    read = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))
    poem = load_poem(a.poem) if a.poem else None
    plan = read(a.plan) if a.plan else None
    if a.cmd == "validate":
        err, warn = validate(read(a.manifest), poem, plan)
        print("\n".join(["ERROR " + e for e in err] + ["WARN " + w for w in warn]) or "OK")
        sys.exit(1 if err else 0)
    text = (json.dumps(scan(poem), ensure_ascii=False, indent=1) if a.cmd == "scan" else
            baseline(poem, plan) if a.cmd == "baseline" else
            json.dumps(build(poem, plan), ensure_ascii=False, indent=2) + "\n")
    Path(a.out).write_text(text, encoding="utf-8") if a.out else print(text)

if __name__ == "__main__":
    main()
