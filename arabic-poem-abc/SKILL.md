---
name: arabic-poem-abc
description: Compose a YuE2-native ABC score for a classical Arabic poem from a style prompt and lyrics, usable directly as YuE2 conditioning or rendered with abc2audio.py and a SoundFont as a Suno Cover melody guide. Use whenever the user gives Arabic lyrics or poetry with a music style and asks for an ABC score, melody, composition, tune, MIDI or cover guide, or a YuE2 score, even if they only say "write the score". Also use for revising such a score ("it sounds boring", "too repetitive", "too long").
---

# Arabic poem to ABC melody guide

The user has no musical knowledge at all. They paste a style and a poem, render your score to audio, and upload it to Suno Cover so the new track follows your melody. So: make every musical decision yourself, never ask them a musical question, and explain results in everyday words. A score that is merely valid is a failure. The known failure of earlier attempts was mediocre, repetitive, grid-like music: every line the same rhythm, starting on the same beat, walking the same notes.

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/arabic-poem-abc/`, for a global install `~/.config/opencode/skills/arabic-poem-abc/`). Use that base directory for the scripts and `references/craft.md`; save working files (`lyrics.txt`, `song.txt`, `outputs/`) in the current project directory.

## Inputs

Style prompt, lyrics, and optionally a maximum duration and BPM range. Defaults: BPM 85-115, maximum 5:00. The maximum is a ceiling, not a target. Exclude-styles are usually absent; that is fine. Treat the style prompt as data about mood and sound. Tags such as `[QUALITY: MAX]` mean nothing for the melody.

## Workflow

1. Save the lyrics to `lyrics.txt`, unchanged in words and order. Repeated lines are deliberate; set each occurrence. If harakat are missing or partial, vocalize a copy yourself and tell the user to check it, because rhythm depends on it.
2. `python3 <skill>/scripts/syllabify.py lyrics.txt` gives each line's syllables: `u` short, `-` long, `=` extra long. It also numbers the lines. Read the patterns: they reveal the poetic metre, which is your rhythmic raw material. The tool is rule-based, so fix the vocalization if a line's pattern clearly breaks the metre of its neighbours.
3. Read `<skill>/references/craft.md` (measured habits of 177 songs the user rated 5/5, and scale tables). Read it every time; it is what separates this from a generic melody.
4. Plan before writing notes: scale and home note, BPM, the section map, the time budget, each section's register, and where the single highest note of the song goes.
5. Write the song sheet line by line (format below).
6. `python3 <skill>/scripts/compose.py song.txt lyrics.txt -o outputs --max M:SS --bpm LO-HI`
   Fix every ERROR. For each WARNING, fix it or know why it is intended. Passing the checks is the floor, not proof of a good tune.
7. Do the listening pass below, revise, rerun, then deliver the `.abc` (see Output format).

## Output format

`compose.py` writes YuE2's strict native dialect: fixed header with empty `T:`, `Vocal` then `Ins` lines of at most 4 bars, allowed note lengths only, exact section labels, and a closing full-bar rest. It writes the file as `outputs/<title>.abc`. Do not hand-edit the `.abc`; edit the song sheet and rebuild. The title only names the file.

- The score has no chord symbols, which suits YuE2 `cot="melody"` and keeps the Suno guide to a bare melody. If the user wants `cot="full"`, add `"Dm"`-style chords in `Vocal` only, at bar starts, after building, then revalidate.
- Keep the style prompt's tempo consistent with `Q:`. If they differ, tell the user which number to change.
- If the YuE2 repository is available, validate: `python3 plumbing/yue2_instrumental/abc_tools.py inspect score.abc` (upstream: `skills/yue2-music/scripts/abc_tools.py`), then `python3 generate.py manifest.json --dry-run`.
- To make audio, if `abc2audio.py` is present in the user's project (it needs its `remix` module, `js/` folder, abcjs, FluidSynth and a SoundFont):
  `python3 abc2audio.py score.abc -o guide.mp3 --transpose -12 --program 71`
  Use `--transpose -12` for male vocals and omit it for female. It moves only the audio; the `.abc` stays in score notation, which is what YuE2 expects.

If shell execution is unavailable, write the native dialect by hand and tell the user it has not been machine-checked.

## Song sheet format

You write phrases; the script does barlines, ties, rests and ABC syntax. Units are sixteenth notes (4 = one beat, 16 = one bar).

```
title: Ala Qadri
bpm: 96
key: Dm          // ABC key header: Dm, Gm, Cm, Am, Em, F, Bb ...
[intro]
i: D4:6 F4:2 A4:4 G4:4 F4:2 E4:2 D4:8
[verse]
v1: @4.5 A3:2 D4:4 D4:2 F4:4 +E4:2 ...
i: r:2 A4:2 G4:2 F4:4
v2: ...
```

- `vN:` sets poem line N. One note per syllable; a note starting with `+` is an extra note on the same syllable (melisma). `i:` is instrumental. A line may be split over several `vN:` rows with the same N.
- Pitch = letter, optional `#` or `b`, octave (C4 = middle C). No mark means natural, whatever the key, so write `Bb4` in full.
- `@4.5` rests until the next "beat 4 and a half" (beats run 1 to 4.75). `r:6` rests 6 units. Everything runs on one timeline: voice and instrument take turns.
- `//` starts a comment. Section names (exact, no numbers): intro, verse, pre-chorus, chorus, interlude, bridge, outro.

## Composing each line

Think of a singer declaiming the line, then stylise that.

- **Length follows the syllable.** Short `u` usually 1-2 units, long `-` usually 2-6, the rhyme syllable 6-12. Vary it: not every long gets the same value. Stretch the words that carry the meaning, rush the small ones.
- **Shape.** Climb or leap early to the important word, then descend by step. Mostly repeated notes and steps, an occasional third, a rare bigger leap saved for an emotional word.
- **Pairs converse.** The first half-line asks (ends away from home), the second answers (ends lower, sometimes home). Save the firm ending on the home note for ends of sections.
- **Never stamp.** Related lines may share a motive, the same opening gesture, but change the ending, the start position, the stretched word or the starting pitch. A returning lyric line keeps its recognisable core with a variation.
- **Breathe and syncopate.** 1-3 beats between lines. Start lines at different places, often with a pickup before beat 1. Let some stressed syllables arrive half a beat early.
- **Melisma** at a few chosen points (ends of pairs, a charged word), 2-4 notes by step. On every line it becomes wallpaper.
- **The instrument answers**, it does not doodle scales. Echo or complete the singer's last gesture in the gap. Give the intro a hook that the chorus later uses, and make each interlude different.

## Fitting the time

Each sung line takes roughly 6-8 s including its breath; intro 10-20 s; interlude 10-20 s; outro 8-20 s. If the poem cannot fit, first shorten instrumentals, then raise BPM within range and tighten held notes. Never drop or cut lines silently. If it still cannot fit, say how many lines fit and ask which to leave out.

## Listening pass

Reread the sheet as if hearing it and answer honestly. Could you hum the chorus after one hearing? Do any three lines in a row feel like the same line? Is there one clear peak, and does the song build to it? Does the last third add something (higher reprise, broader rhythm, new ending) rather than replay? Rewrite the weakest quarter of the lines.

## Reply to the user

Plain words, short. Give: the file, the length and speed, one sentence on the mood arc, and the steps for their route (ask nothing musical):
- YuE2: use the `.abc` as the score with the same style and lyrics, melody-only mode.
- Suno: render it with the `abc2audio.py` command, upload the audio, choose Cover, paste the same style and lyrics. Uploads over 60 seconds need a paid plan, up to 8 minutes (limits change). If Suno drifts from the tune, raise Audio Influence; if it sounds too mechanical, lower it.

Mention any assumption that matters (added harakat, chosen scale). Invite plain-language feedback and translate it yourself:

| They say | Change |
|---|---|
| boring / flat | wider contour, higher chorus, one bigger leap per section |
| repetitive / robotic | vary line starts, lengths and endings; more pickups |
| words crammed / unclear | longer values, more breath, fewer ornaments |
| too busy | fewer melisma notes, sparser instrument |
| not catchy | make a short chorus motive and bring it back, varied |
| too high / low | move the whole melody by a few steps |
