#!/usr/bin/env python3
"""Parse a Suno-style lyrics file and syllabify vocalised Arabic.

Usage:  python prosody.py lyrics.txt        # prints a Markdown report
"""
from __future__ import annotations

import re
import sys
import unicodedata
from dataclasses import dataclass, field

FATHA, DAMMA, KASRA, SUKUN, SHADDA = "\u064e", "\u064f", "\u0650", "\u0652", "\u0651"
FATHATAN, DAMMATAN, KASRATAN, DAGGER = "\u064b", "\u064c", "\u064d", "\u0670"
SHORT = {FATHA: "a", DAMMA: "u", KASRA: "i"}
TANWEEN = {FATHATAN: "a", DAMMATAN: "u", KASRATAN: "i"}
CONS = {
    "ء": "'", "أ": "'", "إ": "'", "ؤ": "'", "ئ": "'", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "H", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s",
    "ش": "sh", "ص": "S", "ض": "D", "ط": "T", "ظ": "Z", "ع": "3", "غ": "gh", "ف": "f",
    "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "و": "w", "ي": "y",
    "ة": "t",
}
# Words whose long "a" is not written.
IMPLICIT_ALEF = {"هذا": 1, "هذه": 1, "هذان": 1, "ذلك": 1, "لكن": 1, "هكذا": 1, "هؤلاء": 1,
                 "الله": 3, "لله": 2, "الرحمن": 5}


@dataclass
class Section:
    header: str
    lines: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.header.split("|")[0].strip()


def parse_lyrics(text: str) -> tuple[str, list[Section]]:
    """Return (style prompt, sections). The style prompt is context only."""
    style = ""
    marker = re.search(r"^\s*Lyrics\s*:\s*$", text, re.M | re.I)
    if marker:
        style, text = text[: marker.start()].strip(), text[marker.end():]
    sections: list[Section] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line == "---":
            continue
        tag = re.fullmatch(r"\[(.+)\]", line)
        if tag:
            sections.append(Section(tag.group(1).strip()))
        elif re.search(r"[\u0621-\u064a]", line):  # non-Arabic lines are stage directions
            if not sections:
                sections.append(Section("Verse"))
            sections[-1].lines.append(line)
    return style, sections


def normalise_line(line: str) -> str:
    line = unicodedata.normalize("NFC", line).replace("\u0640", "")
    line = re.sub(r"[.…،,؛;:!؟?\"'«»()\-]", " ", line)
    return " ".join(line.split())


def _letters(word: str) -> list[tuple[str, set[str]]]:
    out: list[tuple[str, set[str]]] = []
    for ch in word:
        if "\u064b" <= ch <= "\u065f" or ch == DAGGER:
            if out:
                out[-1][1].add(ch)
        elif "\u0621" <= ch <= "\u064a" or ch == "\u0671":
            out.append((ch, set()))
    return out


def diacritic_coverage(line: str) -> float:
    letters = [(c, m) for w in normalise_line(line).split() for c, m in _letters(w)]
    need = [(c, m) for c, m in letters if c not in "اىوي\u0671آ"]
    return sum(bool(m) for _, m in need) / len(need) if need else 1.0


def _phonemes(line: str) -> list[str]:
    """Consonants, short vowels (a i u) and long vowels (aa ii uu) for connected speech."""
    ph: list[str] = []
    is_v = lambda p: p[0] in "aiu"
    for word in normalise_line(line).split():
        letters = _letters(word)
        bare = "".join(c for c, _ in letters)
        implicit = IMPLICIT_ALEF.get(bare) or IMPLICIT_ALEF.get(bare.lstrip("وف"))
        if implicit and bare not in IMPLICIT_ALEF:
            implicit += len(bare) - len(bare.lstrip("وف"))
        sun_skip = False
        for i, (ch, m) in enumerate(letters):
            nxt = letters[i + 1] if i + 1 < len(letters) else ("", set())
            nxt2 = letters[i + 2] if i + 2 < len(letters) else ("", set())
            if sun_skip:
                sun_skip = False
                continue
            vowel = next((SHORT[x] for x in m if x in SHORT), None)
            tanween = next((TANWEEN[x] for x in m if x in TANWEEN), None)
            if ch == "آ":
                ph += ["'", "aa"]
                continue
            if ch in "ا\u0671":
                proclitic = i == 1 and letters[0][0] in "وفبك"
                closed_next = SUKUN in nxt[1] or (nxt[0] == "ل" and SHADDA in nxt2[1])
                wasl = ch == "\u0671" or i == 0 or (proclitic and closed_next)
                if wasl:
                    article = nxt[0] == "ل"
                    if not ph:  # utterance initial: the hamza is pronounced
                        ph += ["'", vowel or ("a" if article else "i")]
                    else:
                        if i == 0 and ph[-1] in ("aa", "ii", "uu"):
                            ph[-1] = ph[-1][0]  # long vowel shortens before a cluster
                        elif not is_v(ph[-1]):
                            ph.append("a" if ph[-2:] == ["i", "n"] else "i")
                    if article and SHADDA in nxt2[1] and SHADDA not in nxt[1]:
                        sun_skip = True  # assimilated lam
                    continue
                if tanween:
                    ph += [tanween, "n"]
                elif ph and ph[-1] == "n" and i > 0 and any(x in TANWEEN for x in letters[i - 1][1]):
                    pass
                elif i == len(letters) - 1 and ph and ph[-1] == "uu":
                    pass  # silent alef after plural waw
                elif ph and ph[-1] == "a":
                    ph[-1] = "aa"
                else:
                    ph.append("aa")
                continue
            if ch == "ى":
                if ph and ph[-1] == "a":
                    ph[-1] = "aa"
                else:
                    ph.append("aa")
                continue
            if ch in "وي" and not (m - {SUKUN}):
                match = "u" if ch == "و" else "i"
                if ph and ph[-1] == match:
                    ph[-1] = match * 2
                    continue
            ph.append(CONS[ch])
            if SHADDA in m:
                ph.append(CONS[ch])
            if ch in "أإ" and not (vowel or tanween or SUKUN in m):
                vowel = "a" if ch == "أ" else "i"
            if tanween:
                ph += [tanween, "n"]
            elif DAGGER in m or implicit == i + 1:
                ph.append("aa")
            elif vowel:
                ph.append(vowel)
    return ph


def syllabify(line: str) -> list[tuple[str, str]]:
    """Return [(syllable, weight)], weight: 'u' light, '-' heavy, '=' superheavy."""
    ph = _phonemes(line)
    is_v = lambda p: p[0] in "aiu"
    nuclei = [i for i, p in enumerate(ph) if is_v(p)]
    out = []
    for n, i in enumerate(nuclei):
        start = i - 1 if i and not is_v(ph[i - 1]) else i
        if n == 0:
            start = 0
        if n + 1 < len(nuclei):
            j = nuclei[n + 1]
            end = j - 1 if not is_v(ph[j - 1]) else j
        else:
            end = len(ph)
        coda = end - i - 1
        mora = len(ph[i]) + coda
        weight = "u" if mora == 1 else "-" if mora == 2 else "="
        out.append(("".join(ph[start:end]), weight))
    return out


def report(text: str) -> str:
    style, sections = parse_lyrics(text)
    out = ["# Prosody report", ""]
    if style:
        out += ["Style prompt (context for mood and maqam only):", "", f"> {style}", ""]
    for sec in sections:
        out += [f"## [{sec.name}]", ""]
        if not sec.lines:
            out += ["Instrumental (no lyrics).", ""]
            continue
        out += ["| n | pattern | syllables | line |", "|---|---|---|---|"]
        for line in sec.lines:
            syl = syllabify(line)
            flag = " (LOW DIACRITICS: vocalise first)" if diacritic_coverage(line) < 0.6 else ""
            out.append(f"| {len(syl)} | `{''.join(w for _, w in syl)}` | "
                       f"{' '.join(s for s, _ in syl)} | {line}{flag} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8-sig") as fh:
        print(report(fh.read()))
