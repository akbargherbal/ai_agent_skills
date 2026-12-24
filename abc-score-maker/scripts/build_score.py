#!/usr/bin/env python3
"""Build an ABC score from a blueprint and check it against the lyrics.

Usage:
  python build_score.py song.blueprint lyrics.txt -o song.abc [--report report.md]
                        [--sections "Intro,Chorus"]

Exit code 0 = no errors (warnings are judgement calls), 1 = errors.
The blueprint format is documented in SKILL.md.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from statistics import mean

from abc_core import (ALTERS, LETTERS, Note, ScoreError, attacks, key_signature, note_text,
                      parse_fragment, slot_lengths, transform)
from prosody import normalise_line, parse_lyrics, syllabify

PLAY_ROLES = ("lazima", "fill", "break")
DEFAULTS = {"title": "Untitled", "meter": "4/4", "unit": "1/16", "tempo": "96", "key": "C",
            "alter": "", "lead": "71", "oud": "24", "progression": "", "peak": ""}
REQUIRED_UNIT = Fraction(1, 16)
NO_CHORD = {"-", "N.C.", "n.c."}


def parse_chords(value: str, where: str = "chords") -> list[str]:
    """Parse a bar-loop of chord symbols such as 'Dm | Bb | Gm | A'."""
    tokens = [t for t in re.split(r"[\s|]+", value.strip()) if t]
    if not tokens:
        raise ScoreError(f"{where}: empty chord progression")
    for tok in tokens:
        if tok in NO_CHORD:
            continue
        if not re.fullmatch(r"[A-G][#b]?[A-Za-z0-9+#]*(?:/[A-G][#b]?)?", tok):
            raise ScoreError(f"{where}: bad chord token {tok!r} "
                             "(use e.g. Dm, Bb, F#m7, Gsus4, C5 or '-')")
    return tokens


@dataclass
class Item:
    role: str           # sing | lazima | fill | break
    source: str
    line_no: int
    start: Fraction = Fraction(0)


@dataclass
class Section:
    name: str
    items: list = field(default_factory=list)   # Item or ("text", line)
    chords: list | None = None
    copied_from: str | None = None


@dataclass
class Line:
    si: int
    text: str
    notes: list
    first: Fraction     # onset of the first pitched note
    last: Fraction      # end of the last pitched note


def read_blueprint(path: Path):
    meta, cells, sections = dict(DEFAULTS), {}, []
    for no, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if m := re.fullmatch(r"\[(.+)\]", line):
            sections.append(Section(m[1].strip()))
        elif m := re.fullmatch(r"def\s+(\w+)\s*=\s*(.+)", line):
            cells[m[1]] = m[2]
        elif m := re.fullmatch(r"(\w+)\s*:\s*(.*)", line):
            key, value = m[1], m[2]
            if not sections:
                if key not in DEFAULTS:
                    raise ScoreError(f"line {no}: unknown header {key!r}")
                value = re.sub(r"(^|\s+)#.*$", "", value)
                if key == "progression" and value.strip():
                    parse_chords(value, f"line {no}")
                meta[key] = value
            elif key == "text":
                sections[-1].items.append(("text", value))
            elif key == "chords":
                sections[-1].chords = parse_chords(value, f"line {no}")
            elif key == "copy":
                src = next((s for s in sections[:-1] if s.name == value), None)
                if src is None:
                    raise ScoreError(f"line {no}: no earlier section called {value!r}")
                sections[-1].copied_from = value
                if src.chords:
                    sections[-1].chords = list(src.chords)
                sections[-1].items += [Item(it.role, it.source, it.line_no)
                                       if isinstance(it, Item) else it for it in src.items]
            elif key == "sing" or key in PLAY_ROLES:
                sections[-1].items.append(Item(key, value, no))
            else:
                raise ScoreError(f"line {no}: unknown item {key!r}")
        else:
            raise ScoreError(f"line {no}: cannot read {line!r}")
    return meta, cells, sections


def expand(source: str, cells: dict, alters: dict, depth: int = 0) -> list:
    """Replace @cell[:mod...] references (cells may use other cells), then parse."""
    if depth > 5:
        raise ScoreError("cells reference each other in a loop")
    events: list = []
    for part in re.split(r"(@[\w:+\-=,'^_/]+)", source):
        if part.startswith("@"):
            name, *mods = part[1:].split(":")
            if name not in cells:
                raise ScoreError(f"undefined cell @{name}")
            events += transform(expand(cells[name], cells, alters, depth + 1), mods, alters)
        elif part.strip():
            events += parse_fragment(part, alters)
    return events


def scalar_run_length(notes) -> int:
    """Longest consecutive run moving by one diatonic step in one direction."""
    best = 0
    run, last_dir = 1, 0
    prev = None
    for n in notes:
        if n.letter is None:
            prev, run, last_dir = None, 1, 0
            continue
        if prev is not None:
            diff = n.step - prev.step
            direction = 1 if diff == 1 else -1 if diff == -1 else 0
            if direction and direction == last_dir:
                run += 1
            elif direction:
                run, last_dir = 2, direction
            else:
                run, last_dir = 1, 0
            best = max(best, run)
        prev = n
    return best


class Score:
    def __init__(self, meta, cells, sections):
        self.meta, self.cells, self.sections = meta, cells, sections
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.keysig = key_signature(meta["key"])
        self.alters = dict(self.keysig)
        for token in meta["alter"].split():
            m = re.fullmatch(r"(\^\^|\^/|\^|__|_/|_|=)([A-G])", token)
            if not m:
                raise ScoreError(f"bad 'alter:' entry {token!r} (examples: _/E  _B  ^F)")
            self.alters[LETTERS.index(m[2])] = Fraction(ALTERS[m[1]])
        num, den = map(int, meta["meter"].split("/"))
        self.unit = Fraction(*map(int, meta["unit"].split("/")))
        self.bar = Fraction(num, den) / self.unit
        self.tempo = int(meta["tempo"])
        self.progression = parse_chords(meta["progression"], "progression") if meta["progression"].strip() else []
        self.peak_decl = meta.get("peak", "").strip()
        self.timeline: list = []   # (section index, role, Item, events)
        self.lines: list[Line] = []
        self.section_spans: list[tuple[Fraction, Fraction]] = []

    def seconds(self, units: Fraction) -> float:
        return float(units * self.unit * 4 * 60 / self.tempo)

    # ---- assembly ---------------------------------------------------------
    def assemble(self):
        pos = Fraction(0)
        for si, sec in enumerate(self.sections):
            sec_start = pos
            text, sung, line_start = None, [], None
            off_beat = False
            for item in sec.items:
                if isinstance(item, tuple):
                    if text is not None:
                        self._close_line(si, text, sung, line_start)
                    text, sung, line_start = item[1], [], None
                    continue
                where = f"[{sec.name}] blueprint line {item.line_no}"
                item.start = pos
                try:
                    events = expand(item.source, self.cells, self.alters)
                except ScoreError as exc:
                    self.errors.append(f"{where}: {exc}")
                    continue
                notes = []
                for e in events:
                    bar_no, offset = divmod(pos, self.bar)
                    if e == "|":
                        problem = offset and (f"'|' falls {offset} units into bar {bar_no + 1} "
                                              f"(a bar is {self.bar} units)")
                    else:
                        over = offset + e.length - self.bar
                        problem = over > 0 and (f"a note overflows bar {bar_no + 1} by {over} units; "
                                                "split it with a tie")
                    if problem and not off_beat:  # later ones are usually knock-on errors
                        self.errors.append(f"{where}: {problem}")
                        off_beat = True
                    if e == "|":
                        continue
                    notes.append(e)
                    pos += e.length
                self.timeline.append((si, item.role, item, notes))
                if item.role == "sing":
                    if text is None:
                        self.errors.append(f"{where}: 'sing:' needs a 'text:' line before it")
                    else:
                        if line_start is None:
                            line_start = item.start
                        sung += notes
            if text is not None:
                self._close_line(si, text, sung, line_start)
            if pos % self.bar:
                if not off_beat:
                    self.errors.append(f"[{sec.name}] ends {self.bar - pos % self.bar} units short of a "
                                       "barline; pad with a rest or adjust the last notes")
                pos += self.bar - pos % self.bar
            self.section_spans.append((sec_start, pos))
        self.total = pos

    def _close_line(self, si, text, notes, start):
        start = start if start is not None else Fraction(0)
        t = start
        first = last = None
        for n in notes:
            if n.letter is not None:
                if first is None:
                    first = t
                last = t + n.length
            t += n.length
        if first is None:
            first = last = start
        self.lines.append(Line(si, text, notes, first, last))

    # ---- helpers ----------------------------------------------------------
    def _note_events(self):
        """Yield (section index, role, item, note, absolute start position)."""
        for si, role, item, notes in self.timeline:
            t = item.start
            for n in notes:
                yield si, role, item, n, t
                t += n.length

    def _section_lead_notes(self) -> dict[int, list]:
        out: dict[int, list] = {i: [] for i in range(len(self.sections))}
        for si, role, _, notes in self.timeline:
            if role == "sing":
                out[si].extend(n for n in notes if n.letter is not None)
        return out

    def _section_bars(self) -> dict[int, int]:
        return {si: int((b - a) / self.bar) for si, (a, b) in enumerate(self.section_spans)}

    def _chord_at_bar(self, si: int, local_bar: int, global_bar: int) -> str:
        sec = self.sections[si]
        if sec.chords:
            return sec.chords[local_bar % len(sec.chords)]
        if self.progression:
            return self.progression[global_bar % len(self.progression)]
        return "-"

    @staticmethod
    def _intervals(notes) -> list[float]:
        out, prev = [], None
        for n in notes:
            if n.letter is None:
                prev = None
                continue
            if prev is not None:
                out.append(abs(n.midi - prev.midi))
            prev = n
        return out

    @staticmethod
    def _event_signature(notes) -> tuple:
        return tuple((n.letter, n.octave, str(n.alter), n.dur, n.scale,
                      n.opens, n.closes, n.tie) for n in notes if n.letter is not None)

    # ---- checks -----------------------------------------------------------
    def check(self, lyrics, selected):
        self._check_lyrics(lyrics, selected)
        self._check_lines()
        self._check_music(partial=selected is not None)

    def _check_lyrics(self, lyrics, selected):
        if selected is not None:
            return
        have = iter(range(len(self.sections)))
        for want in lyrics:
            match = next((i for i in have if self.sections[i].name.lower() == want.name.lower()), None)
            if match is None:
                self.errors.append(f"section [{want.name}] from the lyrics is missing or out of order")
                return
            got = [normalise_line(line.text) for line in self.lines if line.si == match]
            exp = [normalise_line(t) for t in want.lines]
            if got != exp:
                i = next((i for i, (a, b) in enumerate(zip(got, exp)) if a != b), min(len(got), len(exp)))
                self.errors.append(f"[{want.name}] text differs from the lyrics file at line {i + 1}: "
                                   f"expected {exp[i] if i < len(exp) else '(nothing)'!r}, "
                                   f"got {got[i] if i < len(got) else '(nothing)'!r}")

    def _check_lines(self):
        for line in self.lines:
            si, text, notes = line.si, line.text, line.notes
            name = self.sections[si].name
            syl = syllabify(text)
            n = attacks(notes)
            pausal = syl and syl[-1][1] == "u" or (syl and re.search(r"[\u064c\u064d][\s.…]*$", text))
            if n != len(syl) and not (pausal and n == len(syl) - 1):
                self.errors.append(f"[{name}] '{text}': {n} note slots for {len(syl)} syllables "
                                   f"({' '.join(s for s, _ in syl)}); slur notes to make a melisma")
                continue
            slots = slot_lengths(notes)
            heavy = [d for d, (_, w) in zip(slots, syl) if w != "u"]
            light = [d for d, (_, w) in zip(slots, syl) if w == "u"]
            if heavy and light and mean(heavy) < mean(light):
                self.warnings.append(f"[{name}] '{text}': light syllables are held longer than heavy ones")

    def _check_rhythm(self):
        warn = self.warnings.append
        if self.unit != REQUIRED_UNIT:
            self.errors.append(f"unit is {self.meta['unit']}; use unit: 1/16 (L:1/16) so "
                               "sixteenth notes, pickups and syncopation fit the grid")
        lead = [(si, n, t) for si, role, _, n, t in self._note_events()
                if role == "sing" and n.letter is not None]
        if len(lead) >= 16:
            bars: dict[int, list] = {}
            for si, n, t in lead:
                bars.setdefault(int(t // self.bar), []).append(n.length)
            patterns = [tuple(v) for _, v in sorted(bars.items()) if v]
            if len(patterns) >= 12:
                counts = Counter(patterns)
                top_share = counts.most_common(1)[0][1] / len(patterns)
                if len(counts) < max(4, len(patterns) // 10) or top_share > 0.40:
                    warn(f"rhythmic grid lock: {len(patterns)} sung bars use only "
                         f"{len(counts)} rhythm patterns ({top_share:.0%} on one pattern); "
                         "vary note values, rests and phrase starts")
            run = best = 1
            prev = None
            for pat in patterns:
                run = run + 1 if pat == prev else 1
                best = max(best, run)
                prev = pat
            if best >= 3:
                warn("three or more consecutive sung bars repeat the same rhythm; vary the template")
            whole = [n.length * self.unit for _, n, _ in lead]
            values = Counter(whole)
            if not any(d <= Fraction(1, 16) for d in whole):
                warn("no quick notes (1/16 or shorter): the rhythm lacks spark; add short figures/pickups")
            if not any(n.length * self.unit >= Fraction(1, 2) or n.tie for _, n, _ in lead):
                warn("no held notes (half note or longer, or tied across bars): hold key words for suspense")
            if len(whole) >= 24 and len(values) <= 3:
                warn(f"only {len(values)} note values in the whole sung line; vary quick and held values")
            elif values and values.most_common(1)[0][1] / len(whole) > 0.70:
                warn("over 70% of sung notes have the same length; the rhythm is grid-like")
            beat = Fraction(1, 4) / self.unit
            off = sum(1 for _, _, t in lead if t % beat != 0)
            if off / len(lead) < 0.10:
                warn(f"only {off / len(lead):.0%} of note starts fall off the beat; add syncopation and pickups")
        if len(self.lines) >= 4:
            offsets = [line.first % self.bar for line in self.lines]
            distinct = len(set(offsets))
            if all(o == 0 for o in offsets):
                warn("every sung line starts on the downbeat; start some lines with pickups or on a later beat")
            elif distinct < 3:
                warn(f"only {distinct} different line-start positions; use more varied pickups/entries")
            templates: dict = {}
            for line in self.lines:
                sig = tuple(slot_lengths(line.notes))
                if sig:
                    templates.setdefault(sig, set()).add(normalise_line(line.text))
            worst = max((len(v) for v in templates.values()), default=0)
            if worst >= 3:
                warn(f"one rhythm template is used for {worst} different lyric lines; vary the rhythm")

    def _check_contour(self):
        warn = self.warnings.append
        sec_notes = self._section_lead_notes()
        all_intervals: list[float] = []
        for si, sec in enumerate(self.sections):
            line_ints: list[float] = []
            max_run = 0
            for line in self.lines:
                if line.si == si:
                    line_ints += self._intervals(line.notes)
                    max_run = max(max_run, scalar_run_length(line.notes))
            all_intervals += line_ints
            if len(line_ints) >= 8:
                leaps = [i for i in line_ints if i >= 5]
                step_share = sum(1 for i in line_ints if 0 < i <= 2) / len(line_ints)
                if step_share > 0.80:
                    warn(f"[{sec.name}] is {step_share:.0%} stepwise; break the staircase with a leap or a wavy turn")
                if not leaps:
                    warn(f"[{sec.name}] has no leap of a fourth or more; give it one deliberate leap")
                if len(leaps) / len(line_ints) > 0.20:
                    warn(f"[{sec.name}] has {len(leaps) / len(line_ints):.0%} leaps of a 4th+; keep leaps selective")
            if max_run >= 5:
                warn(f"[{sec.name}] contains a straight scalar run of {max_run} notes; turn the contour")
        if len(all_intervals) >= 12:
            step_share = sum(1 for i in all_intervals if 0 < i <= 2) / len(all_intervals)
            leap_share = sum(1 for i in all_intervals if i >= 5) / len(all_intervals)
            if step_share > 0.80:
                warn(f"{step_share:.0%} of sung intervals are stepwise (stepwise bias); add leaps and wavy turns")
            if leap_share < 0.03:
                warn(f"only {leap_share:.0%} of sung intervals are leaps of a 4th+; use deliberate leaps")
            if leap_share > 0.20:
                warn(f"{leap_share:.0%} of sung intervals are leaps of a 4th+; keep them selective")

    def _check_fills_and_dialogue(self):
        warn = self.warnings.append
        grouped: dict[str, list] = {"fill": [], "break": [], "lazima": []}
        for si, role, item, notes in self.timeline:
            if role not in grouped:
                continue
            where = f"[{self.sections[si].name}] blueprint line {item.line_no}"
            pitched = [n for n in notes if n.letter is not None]
            run = scalar_run_length(pitched)
            limit = 4 if role == "fill" else 5
            if run >= limit:
                msg = f"{where}: {role} is a straight scale run ({run} notes); give it a motif shape (turn, repeated note, leap)"
                if role == "fill":
                    self.errors.append(msg)
                else:
                    self.warnings.append(msg)
            sig = self._event_signature(pitched)
            if sig:
                grouped[role].append((si, item, sig, where))
        for role in ("fill", "break"):
            groups: dict = {}
            for si, item, sig, where in grouped[role]:
                groups.setdefault(sig, []).append(where)
            for places in groups.values():
                if len(places) > 1:
                    warn(f"{places[0]}: identical {role} repeated {len(places)} times; "
                         "vary it (sequence, changed ending, rhythm)")
        laz = grouped["lazima"]
        if len(laz) >= 2 and len({sig for _, _, sig, _ in laz}) == 1:
            warn("every lazima occurrence is note-for-note identical; vary at least one return "
                 "(oct+1, seq+2, pedal=..., changed ending)")
        # Literal outro == intro
        sec_sigs: dict[int, tuple] = {}
        for si in range(len(self.sections)):
            sec_sigs[si] = tuple((role, self._event_signature(notes))
                                 for s, role, _, notes in self.timeline if s == si)
        intro = next((i for i, s in enumerate(self.sections) if s.name.lower().startswith("intro")), None)
        outro = next((i for i, s in enumerate(self.sections) if s.name.lower().startswith("outro")), None)
        if intro is not None and outro is not None and sec_sigs[intro] == sec_sigs[outro]:
            warn("[Outro] repeats the intro literally; develop the motif or change the ending/register")
        # Dialogue / intentional silence
        oud = []
        for si, role, item, notes in self.timeline:
            if role == "sing":
                continue
            t = item.start
            for n in notes:
                if n.letter is not None:
                    oud.append((t, t + n.length))
                t += n.length
        gaps = []
        ordered = sorted(self.lines, key=lambda l: l.first)
        for a, b in zip(ordered, ordered[1:]):
            gap = b.first - a.last
            if gap > 0 and self.seconds(gap) >= 0.5:
                gaps.append(any(start < b.first and end > a.last for start, end in oud))
        if len(gaps) >= 4 and all(gaps):
            warn(f"all {len(gaps)} vocal gaps are filled by the instrument; leave some gaps silent "
                 "(intentional silence)")

    def _check_harmony(self, partial):
        if not self.progression and not any(sec.chords for sec in self.sections):
            self.errors.append("no harmonic skeleton: add 'progression: Dm | Bb | Gm | A' in the "
                               "header or 'chords:' in each section")
            return
        bars = self._section_bars()
        chords: list[str] = []
        sec_chords: dict[int, list[str]] = {}
        start_bar = 0
        for si, sec in enumerate(self.sections):
            nb = bars.get(si, 0)
            local = [self._chord_at_bar(si, b, start_bar + b) for b in range(nb)]
            sec_chords[si] = local
            chords.extend(local)
            start_bar += nb
        real = [c for c in chords if c not in NO_CHORD]
        if len(chords) >= 8 and len(set(real)) < 3:
            self.warnings.append(f"harmonic progression uses only {len(set(real))} chord(s); "
                                 "add colour/tension chords for tension and release")
        for si, sec in enumerate(self.sections):
            loc = sec_chords.get(si, [])
            if len(loc) >= 4:
                distinct = {c for c in loc if c not in NO_CHORD}
                if len(distinct) <= 1:
                    self.warnings.append(f"[{sec.name}] stays on one chord; add a chord change "
                                         "(stability, colour, tension)")

    def _check_arc(self):
        warn = self.warnings.append
        sec_notes = self._section_lead_notes()
        sung = [si for si in range(len(self.sections)) if sec_notes.get(si)]
        if not sung:
            return
        def mean_pitch(si):
            return mean(n.midi for n in sec_notes[si])
        vers = [si for si in sung if self.sections[si].name.lower().startswith("verse")]
        chor = [si for si in sung if self.sections[si].name.lower().startswith("chorus")]
        bars = self._section_bars()
        if vers and chor:
            vmean = mean(mean_pitch(si) for si in vers)
            cmean = mean(mean_pitch(si) for si in chor)
            if cmean < vmean + 1.0:
                warn(f"chorus sits only {cmean - vmean:.1f} semitones above the verses; "
                     "lift it at least a whole step (aim 2-4)")
            def density(si):
                b = bars.get(si, 0)
                return len(sec_notes[si]) / b if b else 0
            vd = mean(density(si) for si in vers)
            cd = mean(density(si) for si in chor)
            if cd < vd * 0.9:
                warn(f"chorus is less rhythmically active than the verses ({cd:.1f} vs "
                     f"{vd:.1f} notes/bar); give the pulse more drive")
        total = self.total or Fraction(1)
        midpoints = {si: (self.section_spans[si][0] + self.section_spans[si][1]) / 2
                     for si in range(len(self.sections))}
        final_third = [si for si in sung if midpoints[si] >= total * Fraction(2, 3)]
        all_notes = [n for si in sung for n in sec_notes[si]]
        max_midi = max(n.midi for n in all_notes)
        max_sections = [si for si in sung if any(n.midi == max_midi for n in sec_notes[si])]
        if final_third and not any(si in final_third for si in max_sections):
            names = ", ".join(self.sections[si].name for si in max_sections)
            warn(f"the song's highest note is in [{names}], before the final third; "
                 "save the peak for the climax")
        peak_si = None
        if self.peak_decl:
            match = next((si for si, sec in enumerate(self.sections)
                          if sec.name.lower() == self.peak_decl.lower()), None)
            if match is None:
                self.errors.append(f"peak: section {self.peak_decl!r} not found")
            else:
                peak_si = match
        if peak_si is None:
            cand = [si for si in final_third if si in max_sections]
            peak_si = cand[0] if cand else max_sections[0]
        if peak_si is not None:
            if final_third and peak_si not in final_third:
                warn(f"the climax [{self.sections[peak_si].name}] is not in the final third")
            if peak_si != sung[0]:
                fm, pm = mean_pitch(sung[0]), mean_pitch(peak_si)
                if pm < fm + 1.0:
                    warn(f"the song does not build: peak [{self.sections[peak_si].name}] is only "
                         f"{pm - fm:.1f} semitones above the first sung section")
        if not chor and not self.peak_decl and len(sung) >= 3:
            warn("no Chorus section and no 'peak:' declared; name the climactic section in the "
                 "header so the arc is intentional")

    def _check_music(self, partial):
        warn = self.warnings.append
        self._check_rhythm()
        self._check_contour()
        self._check_fills_and_dialogue()
        self._check_harmony(partial)
        lead = [n for _, role, _, ns in self.timeline if role == "sing" for n in ns if n.letter is not None]
        if lead:
            span = max(n.midi for n in lead) - min(n.midi for n in lead)
            if span > 17:
                warn(f"vocal range is {span:g} semitones; keep it within about an octave and a fourth")
        flat = [(si, role, n) for si, role, _, ns in self.timeline for n in ns]
        leaps = set()
        prev = None
        for si, role, n in flat:
            if n.letter is None:
                prev = None
                continue
            if prev and prev[1] == role == "sing":
                gap = abs(n.midi - prev[2].midi)
                if gap > (7 if prev[0] != si else 12):
                    leaps.add(f"vocal leap of {gap:g} semitones in or into [{self.sections[si].name}]")
            prev = (si, role, n)
        self.warnings += sorted(leaps)

        for si, role, item, ns in self.timeline:
            secs = self.seconds(sum((n.length for n in ns if n.letter is not None), Fraction(0)))
            where = f"[{self.sections[si].name}] blueprint line {item.line_no}"
            if role == "fill" and secs > 2.05:
                warn(f"{where}: fill sounds for {secs:.1f}s (aim for 1-2s)")
            if role in ("lazima", "break") and not 2.9 <= secs <= 12.1:
                warn(f"{where}: {role} sounds for {secs:.1f}s (aim for 3-12s; a short answer is a 'fill:')")

        silent = Fraction(0)
        for _, role, n in flat:
            silent = silent + n.length if role == "sing" and n.letter is not None else Fraction(0)
            if self.seconds(silent) > 12:
                warn("more than 12s of singing with no breath")
                break

        duration = self.seconds(self.total)
        if duration > 480:
            self.errors.append(f"score lasts {duration:.0f}s; Suno uploads are capped at 8 minutes")
        if partial:
            return

        self._check_arc()
        roles = [role for _, role, _, _ in self.timeline]
        if roles.count("lazima") < 3:
            warn("the lazima returns fewer than 3 times")
        if "fill" not in roles:
            warn("no fills, so no call and response")
        if not any(re.search(r"@\w+[^\s]*:oct\+", text) for text in [*self.cells.values(), *(i.source for _, _, i, _ in self.timeline)]):
            warn("no octave lift (@cell:oct+1) anywhere")
        if "motif" not in self.cells:
            warn("no 'def motif = ...' to develop")
        else:
            hits = self.motif_count()
            if hits < 6:
                warn(f"the motif is heard only {hits} times (exact or transposed)")

        counts: dict = {}
        for line in self.lines:
            sig = tuple((n.letter, n.octave, n.dur) for n in line.notes)
            counts.setdefault(sig, set()).add(normalise_line(line.text))
        worst = max((len(v) for v in counts.values()), default=0)
        if worst > 2:
            warn(f"one line melody carries {worst} different lyric lines; vary it "
                 "(sequence, rhythm, changed ending)")

    def motif_count(self) -> int:
        def steps(notes):
            out, tied = [], False
            for n in notes:
                if n.letter is None:
                    continue
                if not tied:
                    out.append(n.step)
                tied = n.tie
            return [b - a for a, b in zip(out, out[1:])]

        motif = steps(expand(self.cells["motif"], self.cells, self.alters))
        song = steps(n for _, _, _, ns in self.timeline for n in ns)
        i = hits = 0
        while motif and i <= len(song) - len(motif):
            if song[i:i + len(motif)] == motif:
                hits, i = hits + 1, i + len(motif)
            else:
                i += 1
        return hits

    # ---- output -----------------------------------------------------------
    def to_abc(self) -> str:
        m = self.meta
        head = ["X:1", f"T:{m['title']}", "C:abc-score-maker", f"M:{m['meter']}", f"L:{m['unit']}",
                f"Q:1/4={m['tempo']}", f"K:{m['key']}",
                "V:Melody name=\"Melody\"", f"%%MIDI program {m['lead']}",
                "V:Oud name=\"Oud\"", f"%%MIDI program {m['oud']}"]
        body, pos = [], Fraction(0)
        for si, sec in enumerate(self.sections):
            bars: list = []
            voices = {v: [] for v in ("Melody", "Oud")}
            rest = {v: Fraction(0) for v in voices}
            dirty = {v: set() for v in voices}
            sec_start_bar = int(self.section_spans[si][0] / self.bar) if si < len(self.section_spans) else 0

            def flush(v):
                if rest[v]:
                    voices[v].append(note_text(Note(None, dur=rest[v]), False))
                    rest[v] = Fraction(0)

            def close_bar():
                for v in voices:
                    flush(v)
                local_bar = len(bars)
                chord = self._chord_at_bar(si, local_bar, sec_start_bar + local_bar)
                melody = " ".join(voices["Melody"])
                if chord not in NO_CHORD:
                    melody = f'"{chord}"{melody}'
                bars.append({"Melody": melody, "Oud": " ".join(voices["Oud"])})
                for v in voices:
                    voices[v].clear()
                    dirty[v].clear()

            for tsi, role, _, notes in self.timeline:
                if tsi != si:
                    continue
                active = "Melody" if role == "sing" else "Oud"
                other = "Oud" if role == "sing" else "Melody"
                for n in notes:
                    flush(active)
                    explicit = False
                    if n.letter is not None:
                        explicit = (n.alter != self.keysig[n.letter] or n.letter in dirty[active]
                                    or n.alter.denominator > 1)
                        if explicit:
                            dirty[active].add(n.letter)
                    voices[active].append(note_text(n, explicit))
                    rest[other] += n.length
                    pos += n.length
                    if pos % self.bar == 0:
                        close_bar()
            if pos % self.bar:
                gap = self.bar - pos % self.bar
                for v in voices:
                    rest[v] += gap
                pos += gap
                close_bar()
            body.append(f"% [{sec.name}]")
            body += [f"% {line.text}" for line in self.lines if line.si == si]
            for i in range(0, len(bars), 4):
                for v in voices:
                    body.append(f"[V:{v}] " + " | ".join(b[v] for b in bars[i:i + 4]) + " |")
        return "\n".join(head + body) + "\n"


def abc2midi_check(abc: str) -> tuple[str, list[str]]:
    if not shutil.which("abc2midi"):
        return "abc2midi not installed, so playback was NOT verified", []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp, "s.abc")
        src.write_text(abc, encoding="utf-8")
        run = subprocess.run(["abc2midi", str(src), "-o", str(Path(tmp, "s.mid"))],
                             capture_output=True, text=True)
    problems = [ln for ln in (run.stdout + run.stderr).splitlines() if re.match(r"(Warning|Error)", ln)]
    if run.returncode and not problems:
        problems = [f"abc2midi exited with code {run.returncode}"]
    return ("abc2midi converted the file cleanly" if not problems else "abc2midi reported problems"), problems


def build(blueprint: Path, lyrics: Path, sections: str | None = None):
    meta, cells, secs = read_blueprint(blueprint)
    selected = [s.strip().lower() for s in sections.split(",")] if sections else None
    if selected:
        first: dict = {}
        for s in secs:
            first.setdefault(s.name.lower(), s)
        if unknown := [n for n in selected if n not in first]:
            raise ScoreError(f"unknown section(s): {', '.join(unknown)}")
        secs = [first[n] for n in selected]
    score = Score(meta, cells, secs)
    score.assemble()
    score.check(parse_lyrics(lyrics.read_text(encoding="utf-8-sig"))[1], selected)
    return score


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blueprint", type=Path)
    ap.add_argument("lyrics", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--sections", help="comma-separated section names: build a short excerpt")
    args = ap.parse_args()
    try:
        score = build(args.blueprint, args.lyrics, args.sections)
    except (ValueError, OSError) as exc:    # ScoreError is a ValueError
        print(f"ERROR: {exc}")
        return 1
    abc = score.to_abc()
    status = "skipped because of errors above"
    if not score.errors:
        status, problems = abc2midi_check(abc)
        score.errors += problems
    lines = ["# Verification report", "",
             f"- Duration: {score.seconds(score.total):.0f}s, {score.total // score.bar} bars",
             f"- Lyric lines set: {len(score.lines)}",
             f"- Motif heard: {score.motif_count() if 'motif' in score.cells and not score.errors else 'n/a'}",
             f"- Playback: {status}", "",
             f"## Errors ({len(score.errors)})", ""] + [f"- {e}" for e in score.errors] + [
             "", f"## Warnings ({len(score.warnings)})", ""] + [f"- {w}" for w in score.warnings]
    report = "\n".join(lines) + "\n"
    print(report)
    if args.report:
        args.report.write_text(report, encoding="utf-8")
    if score.errors:
        print("ABC file not written: fix the errors first.")
        return 1
    args.out.write_text(abc, encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
