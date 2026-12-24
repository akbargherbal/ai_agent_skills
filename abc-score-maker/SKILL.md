---
name: abc-score-maker
description: Turn Arabic lyrics or poetry (often a Suno style prompt plus sectioned lyrics) into a finished, verified ABC melody score that the user renders with a SoundFont and uploads to Suno Cover to guide the melody. Use this whenever the user gives Arabic lyrics and wants an ABC score, a melody, a tune, a lahn (لحن), a سكور or نوتة, a maqam setting, or a melody guide for Suno, even if they only say "make the score for this". Also use it to revise a score this skill produced, especially when feedback says it is flat, repetitive, grid-locked, safe, or lacks a chorus, climax or harmony.
compatibility: Python 3.10+ for the bundled scripts; abc2midi (package abcmidi) to verify playback.
---

# ABC score maker

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/abc-score-maker/`, and for a global install `~/.config/opencode/skills/abc-score-maker/`). Use that base directory for bundled scripts and reference files; save working files in the current project directory.

The user renders your ABC to audio with a SoundFont and feeds it to Suno's Cover feature, which
keeps the melody and replaces the sound. So the melody, harmony and the song's structure are the
whole job. Arrangement, choir, mixing and vocal delivery are Suno's.

A score can be technically correct and still forgettable. The scripts take care of correctness.
Your effort goes into what they cannot judge: a motif that sticks, a lazima that returns with
change, fills that answer the singer, harmony that pulls and releases, and an arc that builds.

**Avoid safe-mode writing.** The known failure of cautious scores is: one `L:1/8` rhythmic grid,
mostly stepwise motion with almost no leaps, three verses at the same energy with no chorus or
peak, no chords, literal copy-paste of the intro/lazima, and a dry scalar fill in every gap.
This skill treats those as defects, not as safe choices.

## Input

Usually one text file: a style prompt, `Lyrics:`, then `[Section | hints]` tags and lines.

- **The style prompt describes the music the user hopes Suno will generate. It is not a list of
  instructions for you.** Read it for mood, energy and maqam. A named maqam is your default,
  because the mode lives in the melody. Words like "massive choir" or "plate reverb" need
  nothing from you.
- Section tags suggest each section's role. Every lyric line is sung, including lines under
  `[Intro]` and `[Outro]`.
- **The lyrics are the user's text.** Do not reword, reorder, drop or add lines. If they are
  poorly vocalised (`prosody.py` flags this), add tashkeel to a working copy, build against that
  copy, and tell the user which readings you chose.
- Extra instrumental sections (an `[Interlude]`, a `[Break]`) may be added around the lyric
  sections; they do not change the words.

Ask a question only if the lyrics themselves are missing or unreadable. Otherwise decide, and
record the assumption in the notes.

## Deliverables

1. `<song>.abc`, the finished score. This is what the user came for, so present it first. It
   contains two monophonic voices plus chord symbols that `abc2midi` renders as harmony.
2. `<song>_notes.md`, short: maqam, tempo, harmonic progression, identity card, arc and peak
   location, where each device from the fundamentals sits (section and approximate time),
   the verification result, deliberate choices/warnings, and how to render.

## Workflow

Scripts are in `scripts/` beside this file. Work in a scratch folder.

### 1. Analyse and plan (before writing any notes)

```bash
python3 <skill>/scripts/prosody.py lyrics.txt
```

Read `<skill>/references/abc_score_fundamentals.md` (hook, lazima, motif, fill, call and response,
octave lift, pedal point, sequence, harmony, silence, rhythmic contrast). Its section 4 is a
worked timeline of a song that landed with the user. For any maqam other than plain Ajam, read
`<skill>/references/maqam.md` (including its chord notes).

Decide and write down (as `#` comments at the top of the blueprint) **before composing**:

- **Maqam, tonic, tempo, meter.** The grid is always `unit: 1/16` (`L:1/16`).
- **Harmonic skeleton first.** Plan a chord loop (3–8 chords) that gives stability, colour
  and tension/release, e.g. `progression: Dm | Bb | F | C` and section overrides where the
  colour changes. Cadence/tension before the chorus or peak; resolve on the tonic at the end.
  For quarter-tone maqamat avoid chord symbols containing the altered degree, or use `-` for
  no chord in those bars.
- **Dramatic arc and peak.** If the lyrics contain a `Chorus`, it must sit higher and pulse
  more strongly than the verses. If the poem is strophic (no `Chorus` tag), do not invent
  words: choose the strongest section in the final third as the climactic section, declare
  `peak: <section>`, and lift its register, rhythm and energy. The intro builds and withholds
  the peak; the outro develops the motif rather than replaying the intro.
- **Rhythm palette.** Plan 16th-note figures, eighths, quarters, and held/tied notes across
  barlines; plan pickups and syncopation so lines do not all start on beat 1. `prosody.py`
  gives each line's syllable pattern (`u` light, `-` heavy, `=` superheavy): that is the
  rhythm skeleton, but vary its surface from line to line.
- **Identity card and dialogue.** A 4–8-note motif with a recognisable contour (include a leap
  or a strong turn, not just a scale), a lazima of 3–12 s that can return transformed, and
  motif-derived fill answers. Decide which gaps stay completely silent for emotional weight.

### 2. Write the identity card and harmony/arc in the blueprint header

Before any section, write the header, chord loop, peak, motif, lazima and answer cell, with a
few `#` comment lines stating the arc. This is the song's contract. Long lyrics make it easy to
drift into a different tune by verse 3; the cells prevent that.

### 3. Write the blueprint

Write section by section, never raw ABC. The builder produces both voices, the rests, the
barlines, the quarter tones and the chord symbols, which are the things that break when typed
by hand.

```text
# Arc: sparse intro -> verse -> lifted chorus (peak, final third) -> developed outro
title: ...
meter: 4/4
unit: 1/16            # always L:1/16 (required)
tempo: 120            # quarter notes per minute
key: Dphr             # C, Dmin, Bb, Ddor, Dphr ... (no quarter tones here)
alter:                # maqam accidentals on top of the key, e.g. _/E
lead: 71              # General MIDI program for the sung line (clarinet)
oud: 24               # instrumental answers (nylon guitar, closest to an oud)
progression: Dm | Bb | F | C    # looping chords; abc2midi adds soft accompaniment
peak: Chorus          # climactic sung section (required if no Chorus tag)

def motif = D2 A4 G4 F4 E2
def laz = @motif | E8 G4 A4 | @motif | E8 D8
def ans = A2 D4 A2 G4

[Intro]
lazima: @laz

[Verse 1]
text: يَا أَيُّهَا الْمُغْتَابُنَا
sing: z12 D4- | D4 A2 G2 F2 E1 F1 G2 A2
fill: z4 @ans

[Interlude]
lazima: @laz:seq+2

[Chorus]
chords: C | Dm
text: يَا أَيُّهَا الْمُغْتَابُنَا
sing: z8 A8 c4 d2 A2 B1 A1 c2 d4

[Outro]
lazima: @laz:oct+1
```

| item | meaning | voice |
|---|---|---|
| `progression:` (header) | looping chord symbols for the whole song (`Dm \| Bb \| F \| C`) | harmony |
| `chords:` (in a section) | chord loop overriding the header for that section | harmony |
| `peak:` (header) | name of the climactic sung section (if there is no `Chorus` tag) | arc |
| `text:` then `sing:` | one lyric line and its melody (several `sing:` allowed) | Melody |
| `lazima:` | the recurring instrumental signature, 3 to 12 s | Oud |
| `break:` | other instrumental passage, such as a development | Oud |
| `fill:` | 1 to 2 s answer in the singer's gap | Oud |
| `copy: Name` | repeat an earlier section's notes/chords exactly; check the lyrics section too. Do not use it to copy the intro as the outro or to duplicate fills | both |

Cell references take transforms, combinable: `@laz:oct+1` (octave), `@motif:seq+2` (move up
two scale steps), `@climb:pedal=G,` (alternate every note with a pedal note). Use transforms to
develop the motif and vary returning lazima/fills; do not paste the same block everywhere.

Chord symbols use roots `A`–`G` with optional `#`/`b`, quality suffixes (`m`, `maj7`, `m7`,
`dim`, `sus4`, `add9`, ...) and optional slash bass; use `-` for no chord. Notes are written in
16th-note units: `D` is a 16th, `D2` an eighth, `D4` a quarter, `D8` a half, `D16` a whole;
ties `-` split held notes across barlines (`D4- | D4`). ABC subset: notes `C,` `C` `c` `c'`,
lengths `2` `3` `/` `3/2`, rests `z`, ties `-`, slurs `( )`, triplets `(3`, grace notes `{d}`,
staccato `.`, accidentals `^ _ = ^/ _/`. Not supported: hand-written chords, `>` `<` repeat
signs. Section names must match the lyric tags; extra instrumental sections may be added.

### 4. Build and check

```bash
python3 <skill>/scripts/build_score.py song.blueprint lyrics.txt -o song.abc --report report.md
```

Errors block the file: wrong unit, rhythm that misses the barline, a line whose note slots do
not match its syllables (a slur or tie counts as one slot), altered or missing lyrics, missing
harmony, a scalar `fill`, `abc2midi` complaints. Fix the first error in each section first,
since later ones often follow from it. If a section still fails after three rounds, rewrite
that section from the identity card. Repeated patching tends to create new errors and flatten
the melody.

Warnings are judgement calls, but the new anti-flatness warnings are the audit for this skill.
Fix them, or keep a deliberate choice and explain it in the notes:

| symptom | blueprint fix |
|---|---|
| `unit is 1/8` error | set `unit: 1/16` and rewrite durations (old eighth = `2`) |
| `no harmonic skeleton` error | add `progression:` and/or section `chords:` |
| `fill is a straight scale run` error | reshape the fill from the motif (turn, repeated note, leap) |
| rhythmic grid lock / only 3 note values / no quick or held notes | mix 16th figures, eighths, quarters and tied notes across barlines |
| every line starts on the downbeat / one rhythm template | add pickups (`z12 ...`), vary starts and rhythms |
| stepwise bias / no leap / scalar run | add a deliberate 4th+ leap, a wavy turn, or a sequence |
| chorus only slightly above verses / less active | lift the chorus register and pulse |
| highest note before final third / peak not final third | move the climax and highest note to the final third, declare `peak:` |
| fewer than 3 chords / section stays on one chord | add colour/tension chord changes |
| identical fill/break/lazima / outro repeats intro | develop with `seq`, `oct`, `pedal`, changed endings; rewrite the outro |
| all vocal gaps filled | leave some gaps silent for emphasis |

Warnings about light syllables held longer than heavy ones, missing fills/lazima/octave lift,
and motif count still matter; fix the real weaknesses and mention deliberate exceptions.

Do not distort a good melody to silence a counter. If `abc2midi` is missing, install it if you
can (`apt-get install abcmidi`). If you cannot, say in the notes that playback was not verified.

### 5. Critique once

Reread the blueprint as a listener, then make targeted edits and rebuild:

- Could someone hum the lazima/motif after one hearing, and does it return with a change?
- Is the rhythm free of a constant template? Are there quick notes, held notes, pickups and
  syncopation, and does each line start differently enough?
- Does the melody leap and wave instead of walking the scale? Are the fills motif-shaped and
  free of dry scalar runs?
- Is there a real chorus/peak in the final third, clearly higher and more energetic than what
  came before? Does the outro develop rather than replay the intro?
- Do chord changes create tension before the chorus/peak and release at cadences? Are melodic
  repeats carried by a chord change or sequence?
- Do the fills answer the line before them, and are some gaps deliberately silent?
- Where do the words turn (grief, defiance, love), and does the melody and harmony turn too?
- After a regenerated or edited section, does it join its neighbours without a jarring leap?

One pass is enough. More rounds cost a lot and rarely improve a melody.

## Composing guidance

- **Rhythm from prosody, on a 1/16 grid.** Start with light = 1 unit, heavy = 2, line end = 3
  or more in 16th units, then vary. Do not repeat the same rhythm template in more than two
  consecutive bars or for every line. Use 16th-note figures for spark, tied/held notes across
  barlines for suspense, pickups before the barline, and syncopation/rests to make the delivery
  breathe.
- **Contour: wave, don't walk.** Mostly steps and repeated-note drives are fine, but every main
  section needs at least one leap of a 4th or more and a non-linear (wavy/turning) shape. Aim
  for roughly 5–15% leaps; avoid >80% stepwise motion and avoid straight scalar runs of 5+
  notes. Repeated notes on one pitch can create intensity.
- **Harmony carries tension and release.** Compose the chord skeleton before the melody. Keep
  repeating melodic shapes over changing chords (melodic sequence), put a tension chord before
  the chorus/peak, and land on the tonic at the end. Chord symbols give `abc2midi` a quiet
  chord/bass accompaniment; keep the two written voices monophonic and clean.
- **Dramatic arc.** Intro spare and building (withhold the peak), verses mid-range, chorus or
  declared peak clearly higher (2–4 semitones) and rhythmically more active, the single highest
  note/energy in the final third, then an outro that develops the motif (octave lift, sequence,
  pedal, changed ending) instead of copying the intro.
- **Develop, don't copy-paste.** A returning lazima should be recognisable but not always
  note-for-note identical. Vary fills with `seq`, rhythm changes and changed endings; never
  paste the intro as the outro; give different lyric lines different melodic shapes/rhythms.
- **Dialogue and silence.** Call and response only works if the singer stops. Hand the pulse
  over (baton pass), use motif-derived fills in chosen gaps, and leave some gaps completely
  silent for emotional weight; do not auto-fill every rest.
- **Melisma** goes on long vowels and line ends, written as slurs. Sparingly: Suno needs to hear
  where the syllables are.
- **Range and texture.** About an octave and a fourth for the sung line (roughly C to f). One
  sung line and one instrumental line at a time; no drones, busy counterpoint or percussion.
  Chord symbols are the harmony layer.

## Telling the user how to render

```bash
abc2midi song.abc -o song.mid
fluidsynth -ni soundfont.sf2 song.mid -F song.wav -r 44100
```

- Quarter tones are written note by note because `abc2midi` ignores them in `K:`. Other ABC
  players may drop them, so recommend an `abc2midi`-based converter for quarter-tone maqamat.
  Whether Suno keeps them in the cover is not guaranteed.
- Chord symbols are standard ABC (`"Dm"`, `"Bb"`, ...). `abc2midi` uses them to add a soft
  chord/bass accompaniment; the written Melody and Oud lines stay monophonic. If a chord
  clashes with a quarter-tone maqam, use `-` for no chord in those bars.
- Suno upload limits, as last checked (late 2026): 60 s on the free plan, 8 minutes on Pro and
  Premier. For a short guide, build an excerpt:
  `--sections "Intro,Chorus"`. Recheck online if the user reports a different limit.

## If Python is unavailable

Write the ABC by hand with the same two-voice layout and `L:1/16`, add chord symbols, check bar
lengths and syllable counts line by line, keep the rhythm/contour/arc/silence rules above, and
state plainly that the score is unverified.
