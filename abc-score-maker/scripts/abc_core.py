"""Minimal ABC melody model: parse, transform and time the subset this skill allows."""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from fractions import Fraction

LETTERS = "CDEFGAB"
SEMITONES = [0, 2, 4, 5, 7, 9, 11]
ALTERS = {"^^": 2, "^/": Fraction(1, 2), "^": 1, "=": 0, "_/": Fraction(-1, 2), "__": -2, "_": -1}
ALTER_TEXT = {v: k for k, v in ALTERS.items()}
FIFTHS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
          "F": -1, "Bb": -2, "Eb": -3, "Ab": -4, "Db": -5, "Gb": -6}
MODES = {"": 0, "maj": 0, "ion": 0, "m": -3, "min": -3, "aeo": -3, "mix": -1, "dor": -2,
         "phr": -4, "lyd": 1, "loc": -5}

TOKEN = re.compile(r"""
    (?P<space>\s+) | (?P<bar>\|\]|\|\||\|) | (?P<triplet>\(3) | (?P<open>\() | (?P<close>\))
  | (?P<grace>\{[^}]*\}) | (?P<deco>![a-z0-9<>+.]+!|[.~]) | (?P<tie>-)
  | (?P<note>(?P<acc>\^\^|\^/|\^|__|_/|_|=)?(?P<pitch>[A-Ga-gz])(?P<oct>[,']*)
      (?P<num>\d*)(?P<slash>/*)(?P<den>\d*))
""", re.X)


class ScoreError(ValueError):
    pass


@dataclass(frozen=True)
class Note:
    letter: int | None          # 0..6 = C..B, None = rest
    octave: int = 4
    alter: Fraction = Fraction(0)
    dur: Fraction = Fraction(1)  # in L: units, as written
    scale: Fraction = Fraction(1)  # 2/3 inside a triplet
    tie: bool = False
    opens: int = 0
    closes: int = 0
    prefix: str = ""             # decorations and grace notes
    triplet_start: bool = False

    @property
    def length(self) -> Fraction:
        return self.dur * self.scale

    @property
    def step(self) -> int:
        """Diatonic position, used for motif matching and sequences."""
        return self.octave * 7 + self.letter

    @property
    def midi(self) -> float:
        return 12 * (self.octave + 1) + SEMITONES[self.letter] + float(self.alter)


def key_signature(key: str) -> dict[int, Fraction]:
    m = re.fullmatch(r"([A-G][#b]?)\s*([A-Za-z]*)", key.strip())
    mode = m.group(2).lower()[:3] if m else None
    if not m or m.group(1) not in FIFTHS or mode not in MODES:
        raise ScoreError(f"unsupported key: {key!r} (use e.g. C, Dmin, Bb, Ddor; "
                         "put maqam accidentals in 'alter:')")
    n = FIFTHS[m.group(1)] + MODES[mode]
    sig = {i: Fraction(0) for i in range(7)}
    order = "FCGDAEB" if n > 0 else "BEADGCF"
    for letter in order[: abs(n)]:
        sig[LETTERS.index(letter)] = Fraction(1 if n > 0 else -1)
    return sig


def parse_fragment(text: str, scale_alters: dict[int, Fraction]) -> list:
    """Return a list of Note objects and "|" markers."""
    out: list = []
    memory: dict[int, Fraction] = {}
    pos, opens, prefix, triplet_left = 0, 0, "", 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ScoreError(f"cannot read ABC at: {text[pos:pos + 20]!r}")
        pos = m.end()
        kind = m.lastgroup
        if kind == "bar":
            out.append("|")
            memory = {}
        elif kind == "triplet":
            triplet_left = 3
        elif kind == "open":
            opens += 1
        elif kind in ("close", "tie"):
            i = next((i for i in range(len(out) - 1, -1, -1) if out[i] != "|"), None)
            if i is None:
                raise ScoreError(f"'{m.group()}' with no note before it in {text!r}")
            out[i] = replace(out[i], tie=True) if kind == "tie" else replace(out[i], closes=out[i].closes + 1)
        elif kind in ("grace", "deco"):
            prefix += m.group()
        elif kind == "note":
            num, slash, den = m["num"], m["slash"], m["den"]
            dur = Fraction(int(num or 1))
            if slash:
                dur /= int(den) if den else 2 ** len(slash)
            triplet = triplet_left > 0
            kw = dict(dur=dur, scale=Fraction(2, 3) if triplet else Fraction(1),
                      triplet_start=triplet_left == 3)
            triplet_left -= 1 if triplet else 0
            p = m["pitch"]
            if p == "z":
                out.append(Note(None, **kw))
                continue
            letter = LETTERS.index(p.upper())
            octave = (5 if p.islower() else 4) + m["oct"].count("'") - m["oct"].count(",")
            if m["acc"]:
                memory[letter] = Fraction(ALTERS[m["acc"]])
            alter = memory.get(letter, scale_alters[letter])
            out.append(Note(letter, octave, alter, opens=opens, prefix=prefix, **kw))
            opens, prefix = 0, ""
    if opens:
        raise ScoreError(f"unclosed slur in {text!r}")
    return out


def transform(events: list, mods: list[str], scale_alters: dict[int, Fraction]) -> list:
    """Apply oct+N / oct-N / seq+N / seq-N / pedal=NOTE to a parsed cell."""
    for mod in mods:
        if m := re.fullmatch(r"oct([+-]\d)", mod):
            events = [e if e == "|" or e.letter is None else replace(e, octave=e.octave + int(m[1]))
                      for e in events]
        elif m := re.fullmatch(r"seq([+-]\d)", mod):
            shifted = []
            for e in events:
                if e != "|" and e.letter is not None:
                    octave, letter = divmod(e.step + int(m[1]), 7)
                    e = replace(e, octave=octave, letter=letter, alter=scale_alters[letter], prefix="")
                shifted.append(e)
            events = shifted
        elif mod.startswith("pedal="):
            pedal = parse_fragment(mod[6:], scale_alters)[0]
            woven = []
            for e in events:
                if e == "|" or e.letter is None:
                    woven.append(e)
                    continue
                if e.scale != 1 or e.tie or e.opens or e.closes:
                    raise ScoreError("pedal= needs plain notes (no triplets, ties or slurs)")
                half = e.dur / 2
                woven += [replace(pedal, dur=half), replace(e, dur=half)]
            events = woven
        else:
            raise ScoreError(f"unknown transform: {mod!r}")
    return events


def note_text(n: Note, explicit: bool) -> str:
    if n.letter is None:
        name = "z"
    else:
        acc = ALTER_TEXT[n.alter] if explicit else ""
        base = LETTERS[n.letter]
        if n.octave >= 5:
            name = acc + base.lower() + "'" * (n.octave - 5)
        else:
            name = acc + base + "," * (4 - n.octave)
    d = n.dur
    if d == 1:
        length = ""
    elif d.denominator == 1:
        length = str(d.numerator)
    elif d.numerator == 1:
        length = f"/{d.denominator}"
    else:
        length = f"{d.numerator}/{d.denominator}"
    return ("(3" if n.triplet_start else "") + "(" * n.opens + n.prefix + name + length \
        + ")" * n.closes + ("-" if n.tie else "")


def attacks(notes: list[Note]) -> int:
    """Syllable slots: a slurred or tied group counts once, rests not at all."""
    count, depth, tied = 0, 0, False
    for n in notes:
        if n.letter is None:
            tied = False
            continue
        if depth == 0 and not tied:
            count += 1
        depth += n.opens - n.closes
        tied = n.tie
    return count


def slot_lengths(notes: list[Note]) -> list[Fraction]:
    slots: list[Fraction] = []
    depth, tied = 0, False
    for n in notes:
        if n.letter is None:
            tied = False
            continue
        if depth == 0 and not tied:
            slots.append(n.length)
        else:
            slots[-1] += n.length
        depth += n.opens - n.closes
        tied = n.tie
    return slots
