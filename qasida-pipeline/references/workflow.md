# WORKFLOW.md — Classical Arabic Poems → Fusion Songs

This is an execution playbook, not a discussion document. Follow it as a sequence of steps for turning any classical Arabic poem into a coherent production (single section or multi-section) in the generation tool (`arabmaqamrock`). Every rule below is the current standing rule — apply it directly.

> **Historical note:** this methodology was first developed on another generation platform, before the migration to `arabmaqamrock`. Rules inferred from that period keep their status labels in the Workarounds section.

---

**Project:** [`arabmaqamrock`](https://github.com/akbargherbal/arabmaqamrock). The paths cited in this file (`docs/`, `manifests/`) are inside that repository.

> **Precedence rule:** this file documents the standing methodology. If the user's live instructions in the current session conflict with a rule here:
> 1. Name the conflicting rule (its section heading + a one-line summary of what it says).
> 2. Ask: update this file to match the new instruction, or apply it just for this session without editing the file?
> 3. Never silently follow this file over what the user just said — this is especially true for tagging, which is still an active area of experimentation.

---

## Phase 0 — Source the Text

0. **Confirm the source, don't silently assume or auto-search.** Check whether the user has actually provided the full, fully-diacritized (mushakkal) text (as a file, pasted data, or a clear reference already in the project). If it's missing or unclear — often just a forgotten attachment, not a request to skip this step — **ask the user directly**: will they supply/attach the verified text themselves, or do they want the assistant to search for a good public-domain edition? Don't default to web-searching on your own initiative.
1. **Once the user confirms they're supplying an already-verified, fully-diacritized (mushakkal) text, that's a green light — proceed directly, no further cross-checking.** The user does this verification work themselves (typically checked against multiple sources, 4-5 passes) before handing it over; re-verifying it is redundant effort, not a safeguard. Cross-checking sources / disputed-verse review only applies in the case where the assistant itself sourced the text (i.e. the user opted for a search in step 0) — in that case alone, pick one authoritative version and note it.
2. Store the poem as structured data — one (sadr, ajuz) pair per verse, indexed from 1.
   - **Split-word verses (tadwir):** the source text sometimes has a genuinely enjambed verse, where one word is split across the sadr/ajuz boundary, e.g.:
     ```
     لَعَمْرِي لَقَدْ أَبْكَيْتِنِي يَا حَمَامَةَ الْـ
     عَقِيقِ وَأَبْكَيْتِ الْعُيُونَ الْبَوَاكِيَا
     ```
     When storing the (sadr, ajuz) pair, **attach the whole word to one hemistich — never split it across the pair**:
     ```
     لَعَمْرِي لَقَدْ أَبْكَيْتِنِي يَا حَمَامَةَ الْـعقيق
     وَأَبْكَيْتِ الْعُيُونَ الْبَوَاكِيَا
     ```
3. **Fixed creative target — do not re-derive per project:** Western symphonic rock/orchestral instrumentation carrying a deep, melismatic, classically-articulated Fus'ha vocal. The Arabic identity comes from the voice, not the instrumentation. Specific instrument choices live in the base prompt (`docs/base-prompt.md` in the `arabmaqamrock` repo) and can change; this pairing does not.

---

## Output Schema — Section JSON

Every project's lyrics deliverable is one JSON file, one object per section:

```json
{
  "sections": [
    {
      "section_id": 1,
      "maqam": "Hijaz",
      "mood": "longing, wistful, tender",
      "title": "الوداع والخطوات الوادعة",
      "lyrics": "///***///\n[Intro | single clean guitar | close-mic'd, plate reverb, short decay]\n..."
    }
  ]
}
```

- `section_id`: 1-indexed, in poem order.
- `maqam`: one of the fixed set only — Hijaz, Nahawand, Ajam, Kurd.
- `mood`: required. Short English tags, max 4, derived from the Phase 1 section-map mood label used to pick the maqam (Phase 2). Example: `"mood": "longing, wistful, tender"`.
- `title`: Arabic section title, from the Phase 1 section map.
- `lyrics`: the full lyrics-box content as a single string, per Phase 5.

---

## Phase 1 — Thematic Segmentation

1. Read the whole poem first. Identify its classical movements where present (nasib/atlal, rahil/tardiyya, madih, fakhr, i'tidhar, hija', closing simile) — not every poem has all of these, and order varies.
2. Find the pivot verses (takhallus) — where the poet visibly shifts subject. These are the section boundaries, not arbitrary verse-count cutoffs.
3. Target 8–12 verses per section as a soft guideline (~3–4 min sung). A thematically tight 5–6 verse unit is fine; don't pad a section that doesn't need it. A single continuous narrative can run to 11–13 verses if splitting it would break the story.
4. Write the section map as a table: section name, verse range, verse count, mood tags (English, max 3 words). Keep it at the top of the project notes.
5. Checkpoint before Phase 5 — **mandatory, never skipped:** compile and present a `baseline.md` file (see "Baseline Checkpoint" below) for user approval. Do not jump straight to JSON/lyrics generation without this file being reviewed and approved first, even when the poem is short or the section/maqam calls seem obvious.

### Special case — short, single-section poems

A short poem (e.g. ~15 verses) does not need thematic splitting at all — treat the whole poem as one section (`section_id: 1`), skip the multi-section arc logic in Phase 2 point 3, and go straight to assigning it one maqam.

**The same pacing principle applies to any short section — whether it's a whole short poem or one section inside a longer poem:** a section can meet the 12–14 sung-unit target on paper (Phase 3) and still feel rushed when generated, because verse count is a proxy for duration, not for breathing room. When a section (short poem or short section of a long poem) risks feeling rushed:
- Default fix: use the section's Chorus repeat (Phase 3) as the breathing mechanism — this is the standing, low-risk tool.
- Optional fix, not a standing rule: split verses into smaller `[Verse]` blocks (2–3 bayt each instead of one long block) to slow the delivery pace.
- Optional fix, not a standing rule, use only if the above two aren't enough: an `[Instrumental Interlude]` or `[Instrumental Break]` (Phase 5, tag vocabulary). This is an available option that worked once (see the Ibn Zaydun note in Phase 3) — it is not required by default, and the Chorus repeat remains the preferred/default breathing tool.

Do not carry over a specific target duration (e.g. "aim for X minutes") from one project to another — log the actual result per project instead (see Phase 3 worked examples).

**Mix balance:** the base prompt already asks for a `vocal-forward mix` (`docs/base-prompt.md`). Dense verses squeezed into a short runtime leave little breathing space between lines, which can leave instrumentation sitting at the same level as the vocal — one more reason to use the pacing tools above. No fixed duration target is set.

---

## Phase 2 — Assign a Maqam per Section

1. Choose from a fixed set of four maqams only: **Hijaz, Nahawand, Ajam, Kurd**. Match each section's mood (from the Phase 1 table) to whichever fits best.

   | Mood / character | Maqam |
   | --- | --- |
   | Longing, yearning, deep romantic ache | Hijaz |
   | Elegy, deep sorrow, parting | Hijaz |
   | Quiet sadness, gentle nostalgia | Nahawand |
   | Calm narration, description, inner dialogue | Nahawand |
   | Pride, zeal, triumph | Ajam |
   | Praise, celebration, glad tidings | Ajam |
   | Tension, anticipation, warning | Kurd |
   | Mystery, awe, gravity/formality | Kurd |

2. One maqam per section — no mid-section maqam changes. If a section genuinely needs two moods, split it (back to Phase 1).
   - **Semantic Choking warning (Kurd + battle/destruction scenes):** when Kurd is assigned to battle, destruction, or fire imagery, balance the section's mood tags toward solemn/regal/epic (`Solemn majesty`, `Stately tragic power`) rather than purely violent/dark language — this reduces the risk of the model drifting toward a Black/Doom Metal character that conflicts with the project's symphonic-rock style.
3. Build a deliberate arc across the whole poem: reuse a maqam for sections that share emotional DNA (e.g. opening lament and closing appeal). Reserve any maqam with a very distinct color (typically Hijaz) for the one moment that's genuinely unique.
4. If a section mixes two moods, assign the maqam by numeric majority of verses (e.g. 4 verses of parting + 9 of pride in comrades → Ajam).

---

## Baseline Checkpoint (`baseline.md`)

A required stop between Phase 2 and Phase 5. Do not begin lyrics-box engineering (Phase 5) or generate the output JSON until this file exists and has been approved by the user — this holds even for a short poem where the section/maqam calls feel obvious; skipping straight to JSON generation is the failure mode this checkpoint exists to prevent.

Compile a `baseline.md` file containing:

1. **Final section table** (from Phase 1 + Phase 2): section number, verse range, verse count, title, assigned maqam — or, for a short single-section poem (Phase 1 special case), one line describing the sole section and its maqam.
2. **Phonetic/orthographic fix list**: every word converted for a Workarounds-section fix in this project, with its verse location — see "Workarounds / Known Model Glitches" below for the full rules. This list mixes different kinds of entries and should not treat them the same way:
   - **Doubled-lam-after-al Uthmani rewrite:** now a standing rule, applied automatically to every matching word without exception — **except the divine name, which keeps the plain alif (see the exception under "Uthmani orthography fixes")**. Still logged here, but purely for documentation/traceability — the log is a record of what was converted, not a case-by-case decision point.
   - **Hidden-mad Uthmani rewrite (e.g. هذا، ذلك، أولئك، لكن):** same status as the doubled-lam rule — a standing rule, applied automatically to every matching word (elided mad not written as a full alif) without exception. Every occurrence in the poem is first collected here for documentation, then written in Uthmani orthography in the lyrics box (Phase 5) by default — no per-occurrence judgment call, no listening confirmation required first. Only if a specific occurrence is later confirmed to glitch on generated audio does it get a local Phase 6.5 fix (spelled as pronounced, e.g. `لاكن`) — this doesn't roll back the standing rule for the rest of the poem.
   - **Everything else (waw al-fariqa drop, etc.):** remains a per-occurrence judgment call, applied only after individual review — not a blanket rule applied silently.
3. **Watch-list — verses at risk of the wasl-read-as-waqf glitch:** flag every verse whose sadr ends in tanwin (the one necessary, not sufficient, condition observed so far — see "End-of-hemistich wasl read as waqf" below). This is a **notice list, not a correction pass**:
   - Default: no formatting or wording change is made to these verses up front. They stay on the normal path through Phase 5/6 like any other verse.
   - Present the list to the user at the baseline checkpoint so they can decide, case by case, whether to pre-emptively adjust a specific verse (context-dependent — e.g. a verse they already suspect will be a dense/climactic section) or leave it as-is and wait for the test clip.
   - Only escalate to an actual fix (Phase 6.5, surgical, single segment) once the glitch is **confirmed on generated audio** for that verse — never based on the watch-list flag alone. The flag is a reason to listen closely, not a reason to intervene before generation.

Present `baseline.md` to the user and get explicit approval before moving on.

---

## Phase 3 — Buffer Verses & Padding

1. **Buffer verses:** echo the section's own first verse softly at the very start (doubles as the Phase 5 intro technique) and repeat its own last verse softly at the end. This gives literal audio material to crossfade against in Phase 7.
2. **Shared target: 12–14 sung units per section.** This is a counting exercise: sum each section's original verse count; if short of 12–14, repeat exactly as many verses as needed, pulled only from material already in the section — never write new lyrics.
   - Sections at 12–13 original verses usually need no lyrical repeat — buffer-in/out alone lands them at 14–15.
   - Sections clearly under target: repeat the section's single strongest/most iconic couplet as a `[Chorus]` (2x, verbatim) to close the gap.
   - Still short after one chorus repeat: add a short instrumental interlude (a few bars, no new lyrics) before/after the chorus.
3. Do the padding pass only after the section's base pacing/vocal take is confirmed.

**Worked example — Fath Amouriyya (Abu Tammam), 7 sections:** S2 (Nahawand, 12 verses) and S3 (Kurd, 13 verses) served as baseline with no internal repeat (14–15 units from buffering alone). Each shorter section repeated its own thematic-peak couplet as Chorus: S1 (Ajam, 10v) → 14; S4 (Nahawand, 10v) → 14; S5 (Hijaz, 9v) → 13; S6 (Kurd, 8v) → 12; S7 (Ajam, 9v) → 13. All seven sections landed in a near-uniform 12–15 unit band despite original verse counts ranging 8–13.

**Worked example — Ibn Zaydun, single-section poem (15 verses, "إني ذكرتك بالزهراء مشتاقا"):** landed at 17 sung units from buffer-in/out alone — inside the 12–14+ range on paper — but the generated take still felt rushed. Fix applied for this project only: one Chorus repeat (the section's peak couplet) + one `[Instrumental Break]` after it. Result: felt natural. **Log the actual result (including duration) per project; don't assume it carries over.**

---

## Phase 4 — Lock the Generation Preset

1. Generation settings follow `docs/generation-defaults.md` in the `arabmaqamrock` repo (adapter pair, `lora_ar_scale`, `guidance_scale`, `cot`, `quantile`, etc.). The singer's identity comes from the LoRA itself — there is no separate Voice/Persona to create.
2. Set the preset once and don't change it for the rest of the project. Only maqam and lyrics content vary between sections. Test or sweep manifests may override a value, but must state what changed and why.
   - Log the actual values used **per project** (the manifest records them) — do not assume a prior project's values carried over unless confirmed for the current project.
3. Generate a 30–60s test clip per section before a full render. Check: vocal pacing/stretch, pronunciation of phonetic spellings, whether the target maqam came through.

---

## Base Prompt (copy of `docs/base-prompt.md`)

**⚠️ Verify before use:** this is a copy and may go stale. Check [`docs/base-prompt.md` in the repo](https://github.com/akbargherbal/arabmaqamrock/blob/main/docs/base-prompt.md) and confirm it is still current. If they differ, the repo wins and this copy gets updated.

```text
arabmaqamrock, classical arabic, melismatic, microtonal ornaments, belting, tarab, Khaliji, emotive expressive delivery, symphonic metal, powerful operatic performance, rhythm guitar, electric oud, epic, clear enunciation, vocal-forward mix, crisp consonants, audiophile, call and response, backing vocals, rich layered vocal harmonies, massive choir, Maqam <Maqam>, <Western scale>, mood: "<mood>"
```

### Maqam dictionary

| Maqam | Write beside it | Notes |
|---|---|---|
| Hijaz | `Phrygian Dominant` | augmented second between the 2nd and 3rd degrees |
| Kurd | `Phrygian Mode` | lowered 2nd gives the dark, tense colour |
| Nahawand | `Natural Minor Scale (Aeolian)` | closest Western relative |
| Ajam | `Major Scale (Ionian)` | closest Western relative |

These are prompt hints, not theory claims: the Arabic maqam name carries the idiom, and the Western scale is only the nearest familiar frame.

---

## Phase 5 — Lyrics Box Engineering

Applies per section, inside the lyrics box only (the style prompt is separate — see `docs/base-prompt.md` — and set once, not per section).

1. First line: `///***///`.
2. Anchor Intro tag, immediately followed by the section's first line, no hum/pre-echo:
   `[Intro | single clean instrument | close-mic'd, plate reverb, short decay]`
   - Use the same instrument in this tag across every section — it's a consistent sonic signature.
   - Name the specific technique, not a generic adjective (`plate reverb, short decay` / `close-mic'd`, not "reverb" or "commanding") — generic words pull toward the model's most common/mainstream association.
   - No vocal-quality word in the Intro tag — Intro is instrument + space only.
3. Tag schema: every `[Verse]`/`[Chorus]`/`[Bridge]`/`[Intro]` header follows `[Section | vocal quality | instrumentation]` — short phrase, 2–5 words per slot, one clause. Never stack a cause/exception/result into one tag.
4. **Vocal-quality descriptor: set once, as an anchor, never repeated or intensified in the same section.** State it at `[Verse 1]`/first `[Chorus]`; leave later headers in the same section bare. A reinforcing restatement (`vocals *still* forward`) is read by the model as a new, additional push in that direction, not continuity — this compounds into an over-driven vocal by the section's later verses. A genuine mood shift later in the section gets a new plain descriptor (`vocals softening`) — never a continuity word ("still", "remains", "keeps").
5. **Instrument tags: dramatic beats only, 2–3 per section.** Not after every hemistich. Pull only from the instrument palette already in the style prompt; never introduce an instrument in the lyrics box that isn't in the style prompt.
   - Never use percussive-hit verbs (`hit`, `crash`, `slam`, `smash`) in an instrument tag — even without naming drums, these verbs alone can summon a drum hit. Use sustain/build verbs instead: `swell`, `build`, `rise`, `resolve`. **`surge` is excluded from this list** — it tends to read as a sustained, continuous wall-of-sound push that can crowd out the vocal and add harshness, rather than a single controlled dynamic beat.
   - **`[Verse 1]` instrumentation:** no explicit distorted/overdriven electric guitar in `[Verse 1]`. Keep Verse 1 to muted/clean/sparse instrumentation (`muted rhythmic guitars`, `sparse bass`, `clean acoustic`) so the vocal sits clearly on top; reserve distorted guitar for `[Chorus]`, and there only as a `swell`.
   - No intensity/directional adjectives in section headers (`intensifying`, `pulling back`, `slightly`, `commanding`, `softening` applied to instruments). If a section has a genuine instrumental pivot, tag it as a single plain mid-line cue (`[strings swell]`) at the actual beat — not as a header adjective.
   - Name the section's maqam directly inside its single main pivot tag only (the one dramatic-beat tag doing the heaviest lifting), e.g. `[guitars & strings swell — Nahawand]`. Do not scatter the maqam name across minor cues.
6. Tag density: after a full pass, split tags into **functional** (Intro tag, each section's vocal anchor, Outro buffer, any Phase 3 padding mechanism — never touch) and **decorative** (anything restating the header, any adjective on `[Chorus]` beyond the bare label — cut ruthlessly). One instrument tag per genuine dramatic beat; most sections justify one, or none beyond the header.
7. Melismatic stretch: append `...` to the end of every ajuz's rhyme word (and 1–2 extra climactic lines per section).
   - **Rhyme-vowel extension (in use in the Harith project, together with rule 7a):** the rhyme word is extended before the `...` so the singer holds the final syllable; `...` alone proved too weak to stretch a hamza rhyme.
   - **Hamza rhyme (ء) — current rule, provisional (subject to testing):** the rhyme extension is **plain alif + hamza with damma + `و`**, i.e. the pattern `…اءُو...`, e.g. `الثَّوَاءُو...`. **Do not use the alif-madda form (`آءُو`)**: in testing, the model sometimes pronounced the hamza oddly inside the alif-madda. History: four forms were tried on the same word (`الثَّوَاءُ`): A `الثَّوَاءُو...`, B `الثَّوَآءُو...`, C `الثَّوَآءُ...`, D `الثَّوَاؤُو...`. B won an earlier random-sample test, but it later gave negative results intermittently, so the rule reverted to A (used in the first Harith drafts). Still under testing — spot-check hamza-rhyme verses on the test clip.
   - **Kasra-ending hamza rhyme (user's choice, same style as B, untested):** `…آئِي...`, e.g. `السَّمَآئِي...` (alif-madda + hamza-on-ya with kasra + `ي`) — the Harith poem has one such verse.
   - **Not yet established:** the matching form for a fatha-ending hamza rhyme, and the extension for non-hamza rhymes — confirm with the user and test before assuming.
7a. **Line layout — phrase cells (succeeded on khafif; try it elsewhere only if rushing shows up).** Lesson from Mu'allaqat al-Harith (khafif): the meter is short and light, so merging sadr+ajuz onto one line — and even a plain one-line-per-hemistich layout — made the singer rush and under-articulate words. The fix is the opposite of merging: give the singer more pauses, not fewer. After several unsatisfying merge/split trials, writing each bayt as 3–4 short lines ("breath cells"), the way a singer or composer would phrase it, was tested and judged clearly better by the user.
   - **Trigger / scope:** this is not a blanket rule for all short meters. It is documented as having worked on khafif. If the same rushed, hurried delivery recurs in another meter, try the same layout there (test clip first).
   - **Cell size:** 2–4 words (up to 5 only when the words are short). Typical bayt = 3 lines (e.g. 3-2-3, 4-1-3); 4 lines for verses of 10+ words, litanies, or a punch-line ending; 5 only as a rare exception.
   - **Where to cut:** at sense/syntax joints (clause, prepositional phrase, place name, idafa unit, list item). Prefer not to cut a mudaf from its mudaf ilayh or a particle from what it governs. The sadr/ajuz boundary is **not** binding here — the cells replace it. (Phase 0 point 2, attaching split words whole, still applies to the stored (sadr, ajuz) pair.)
   - **Last line = the rhyme cell:** at least two words, carrying the rhyme-vowel extension + `...` (rule 7).
   - **Heavy words:** a word with strong articulation or weight (e.g. `بِخَزَازٍ`, "to stare fixedly") may sit alone on its own line as a held hinge between a setup line and its answer line. Use sparingly — roughly five per poem — or the effect is lost.
   - **Repeated structure** (anaphora, litanies such as `أَمْ عَلَيْنَا…`, `وَلَا… وَلَا…`, `مِنْ… وَمِنْ…`): one cell per repetition, preserving call-and-response.
   - **Consistency:** the same segmentation wherever a verse recurs (Intro buffer-in, Chorus repeats, Outro buffer-out).
   - **Scope of the extension:** only the final rhyme word of each bayt is written out extended. Internal words are never extended, even when they are hamza words (e.g. `وَالْبَلَاءُ` in `وَالْبَلَاءُ بَلَاءُو...`).
   - **Musarra' opening verse** (the sadr also rhymes): the sadr's rhyme word is left plain (`أَسْمَاءُ`) — we want it stretched, but the model is left to do it by itself — followed by `،`.
   - **Not applied by default:** extra punctuation inside bayts and blank lines between bayts — untested levers, to be tried only on request.
8. Buffer-in/out: repeat the first couplet across `[Intro]` + `[Verse 1]`; repeat the section's last couplet in `[Outro]`.
9. **Outro tag — standing format:** `[Outro | vocal quality | instrumentation]`, keeping the full 3-part schema (not a bare `[Outro | instrumentation]`). This is the default for all new sections.
10. Insert any Phase 3 chorus/refrain/instrumental padding directly into this same lyrics-box structure.
11. **Divine name spelling:** every form of لفظ الجلالة is written with a plain alif (`اللَّهُ`)، never alef wasla (`ٱللَّهُ`) — an explicit exception to the doubled-lam Uthmani rewrite (see "Uthmani orthography fixes", rule a). Before finalizing, search the output for `ٱللَّ`; any hit is an error (other doubled-lam words in Uthmani form are written `ٱلَّ…` with a single lam, so they never match this search).

### Optional tool — Instrumental Interlude / Break (not a standing rule)

Use only if the Chorus repeat (Phase 3) and verse-block splitting (Phase 1, short-section note) aren't enough to prevent a section feeling rushed. Format: `[Instrumental Interlude | instrumentation]` or `[Instrumental Break | instrumentation — maqam]` (no vocal-quality slot; name the maqam here only if this is the section's main pivot tag). Default preference remains the Chorus repeat — treat this as a fallback, not a routine addition.

**Worked example** (Abu Tammam, Fath Amouriyya, Section — Maqam Nahawand):

```
///***///
[Intro | single clean guitar | close-mic'd, plate reverb, short decay]
تَدْبِيرُ مُعْتَصِمٍ بِاللَّهِ مُنْتَقِمٍ
لِلَّهِ مُرْتَقِبٍ فِي اللَّهِ مُرْتَغِبِ...

[Verse 1 | firm resolute vocals | steady bassline and rhythmic rock guitars]
تَدْبِيرُ مُعْتَصِمٍ بِاللَّهِ مُنْتَقِمٍ
لِلَّهِ مُرْتَقِبٍ فِي اللَّهِ مُرْتَغِبِ...
لَوْ يَعْلَمُ الْكُفْرُ كَمْ مِنْ أَعْصُرٍ كَمَنَتْ
لَهُ الْعَوَاقِبُ بَيْنَ السُّمْرِ وَالْقُضُبِ...
وَمُطْعَمِ النَّصْرِ لَمْ تَكْهَمْ أَسِنَّتُهُ
يَوْماً وَلَا حُجِبَتْ عَنْ رُوحِ مُحْتَجِبِ...
لَمْ يَغْزُ قَوْماً وَلَمْ يَنْهَضْ إِلَى بَلَدٍ
إِلَّا تَقَدَّمَهُ جَيْشٌ مِنَ الرُّعُبِ...
لَوْ لَمْ يَقُدْ جَحْفَلاً يَوْمَ الْوَغَى لَغَدَا
مِنْ نَفْسِهِ وَحْدَهَا فِي جَحْفَلٍ لَجِبِ...

[Chorus | commanding soaring vocals | full orchestral build and guitar swell — Nahawand]
رَمَى بِكَ اللَّهُ بُرْجَيْهَا فَهَدَّمَهَا
وَلَوْ رَمَى بِكَ غَيْرُ اللَّهِ لَمْ يُصِبِ...
مِنْ بَعْدِ مَا أَشَّبُوهَا وَاثِقِينَ بِهَا
وَاللَّهُ مِفْتَاحُ بَابِ الْمَعْقِلِ الْأَشِبِ...

[Verse 2]
وَقَالَ ذُو أَمْرِهِمْ لَا مَرْتَعٌ صَدَدٌ
لِلسَّارِحِينَ وَلَيْسَ الْوِرْدُ مِنْ كَثَبِ...
أَمَانِياً سَلَبَتْهُمْ نُجْحَ هَاجِسِهَا
ظُبَى السُّيُوفِ وَأَطْرَافُ الْقَنَا السُّلُبِ...
إِنَّ الْحِمَامَيْنِ مِنْ بِيضٍ وَمِنْ سُمُرٍ
دَلْوَا الْحَيَاتَيْنِ مِنْ مَاءٍ وَمِنْ عُشُبِ...

[Chorus]
رَمَى بِكَ اللَّهُ بُرْجَيْهَا فَهَدَّمَهَا
وَلَوْ رَمَى بِكَ غَيْرُ اللَّهِ لَمْ يُصِبِ...
مِنْ بَعْدِ مَا أَشَّبُوهَا وَاثِقِينَ بِهَا
وَاللَّهُ مِفْتَاحُ بَابِ الْمَعْقِلِ الْأَشِبِ...

[Outro | deep male vocals | clean electric guitar]
إِنَّ الْحِمَامَيْنِ مِنْ بِيضٍ وَمِنْ سُمُرٍ
دَلْوَا الْحَيَاتَيْنِ مِنْ مَاءٍ وَمِنْ عُشُبِ...
```

**Style prompt:** the default style (`docs/base-prompt.md`) includes `backing vocals`, placed right after `call and response`. It is part of the project's fixed style (set once, like the rest of the style prompt), not something varied per section. The style prompt is positive-only — there is no exclude list.

---

## Phase 6 — Generate, Section by Section

1. Same generation preset every time (Phase 4). Only maqam and lyrics content change.
2. Test clip first, full section second.
3. Target a solid take (7/10+) before moving on — don't chase a perfect take on the first pass.
4. Log every kept take: section name, take number, maqam used, settings.
5. If a passage rushes, drifts, or mispronounces a word, go to Phase 6.5 before regenerating the whole section.

---

## Phase 6.5 — Post-Generation Lyric-Error Fixes

Principle: **repair the take, don't re-roll the song.** Replace only the smallest unit that contains the defect, keeping voice/groove/arrangement identical to the approved take. The full procedure lives in the `arabmaqamrock` repo:

- `docs/guides/fixing_ai_music_mispronunciations.md` — the field guide (export tokens at generation, token check, unit selection, consonant-onset comps, verification).
- `docs/guides/repair_session_runbook.md` — the operational runbook (intake, defect card, batch, comp, verify, listen, package).

Reference case: a single mispronounced word (`مِلَّتِي`) fixed by replacing a ~1.5 s window of a full take, with everything outside the window byte-identical.

**Exception — vocal masked by instrumentation, or high-frequency sizzle/aliasing in the background:** this is not a word-level defect, so a local repair won't fix it. Edit the section's tags directly (swap loud/distorted instrument cues for `muted`/`swell` variants, ease dense-verse compression per the Phase 1 mix-balance note) and regenerate.

---

## Phase 7 — Assembly (Audacity)

1. Export every section's audio.
2. Import in verse order.
3. Trim into the buffer-verse repeats at each boundary and crossfade there.
4. Full front-to-back listen. If one section's vocal identity/pacing drifts from its neighbors, regenerate just that section (same generation preset).
5. Export the final track.

---

## Workarounds / Known Model Glitches

Stopgaps, not permanent orthography rules — revisit periodically as the model improves. Each entry: the rule to apply, why, and its confidence status.

### Split-word verses (tadwir) — not a model glitch, a source-text fix

**Rule:** see Phase 0, point 2. A verse whose source text splits one word across the sadr/ajuz boundary must have that word attached whole to one hemistich when stored as the (sadr, ajuz) pair — never split.
**Why this belongs here as a pointer, not a new glitch entry:** unlike the rest of this section, this isn't a generation artifact — it's a data-integrity fix applied once at text ingestion (Phase 0), before any lyrics-box engineering or generation happens. Listed here only so it isn't confused with the wasl/waqf entry below, which *is* a generation-time issue.
**Status:** standing rule, not confidence-graded (it's a formatting correctness fix, not an inferred pattern).

### Gravitational Well — drift toward generic Western pop-rock

**Rule:** name the section's maqam directly inside its single main pivot instrument tag, e.g. `[guitars & strings swell — Nahawand]`. Reserve this for the one or two genuinely load-bearing tags per section; never inside the Intro tag.
**Why:** pairing a named maqam with a Western instrument inside one tag is an unusual/rare combination in the model's training data, which keeps the model in maqam-flavored territory instead of drifting to a generic Western default — this effect gets worse, not better, if drum cues are removed without something else taking their place (an unusual drum+maqam pairing was itself doing this job before).
**Status: confirmed** by listening test (with/without the fix, same section).

### Percussive-hit verbs in instrument tags summon drums

**Rule:** never use `hit`, `crash`, `slam`, `smash` in an instrument tag, even naming only non-percussion instruments. Use `swell`, `build`, `rise`, `resolve` instead — `surge` is excluded (see Phase 5) because it tends to read as a sustained, continuous wall-of-sound push that can crowd the vocal, rather than a single controlled beat.
**Why:** these verbs carry a strong drum-kit association in the training data independent of which instruments are named.
**Status: partially confirmed** — inferred from the gravity-well pattern, applied preventively; not yet isolated in its own A/B test.

### Repeated/escalating vocal-quality tags read as new commands

**Rule:** set each section's vocal-quality descriptor once, at its first appearance, and don't repeat it — even in a softer form ("still", "remains", "keeps"). A genuine mood shift gets a new, distinct descriptor instead. Never ask the model to "lower" or "reduce" vocal level — that's itself a new instruction with unpredictable results. This also applies to intensity/directional words in instrument headers (`intensifying`, `pulling back`, `commanding`) — strip these from headers; if a real pivot needs marking, use one plain mid-line instrument cue instead.
**Why:** The model reads a reinforcing restatement as an additional push in that direction, not "hold the current level" — this compounds into an over-driven vocal or over-busy arrangement by the section's later verses.
**Status:** vocal-tag version **confirmed** by listening test. Header intensity-adjective version **unconfirmed**, applied preventively — spot-check before promoting to confirmed.

### Uthmani orthography fixes for correct pronunciation

Two standing, unconditional sub-rules live under this heading. Both are default formatting steps — not confidence-graded, not case-by-case, not contingent on a prior listening confirmation. (Unrelated to the tanwin/wasl-waqf watch-list entry below, which remains a separate, case-by-case, listen-first item — the two are not to be conflated.)

**a. Doubled lam from the definite article.** Whenever a word carries a shadda-doubled ل immediately preceded by the definite article ال (الليل, اللعن, اللاتي, اللواتي, الذي/التي, and every other word matching this pattern — no exceptions), rewrite it in Uthmani-style orthography in the lyrics box only (not the reference text): alef wasla (`ٱ`) + single ل carrying the shadda + small Quranic sukun (`ۡ`) if there's an internal sukun. Keep the i'rab ending exactly as it was. Example: `الليل` → `ٱلَّيۡل`.
- **Scope:** applies uniformly to every word matching this pattern, explicitly including the relative pronouns (الذي/التي/الذين/اللاتي/اللواتي) — no category is carved out (**the one and only exception is the divine name, see below**), and no case-by-case judgment call is made about whether a given occurrence "counts" or is "a familiar enough word to leave alone."
- **Exception — the divine name (لفظ الجلالة), including its prefixed forms:** do **NOT** apply the Uthmani rewrite. Write it with a plain alif (`ا`, U+0627), never alef wasla (`ٱ`, U+0671), with the source diacritics unchanged: `اللَّهَ`، `اللَّهُ`، `اللَّهِ`، `بِاللَّهِ`، `وَاللَّهِ` (and any other prefixed form of the same name, e.g. `فَاللَّهُ`، `تَاللَّهِ`، `يَا اللَّهُ`; `لِلَّهِ` has no alif and is untouched).
  - **Why:** the Uthmani spelling (`ٱللَّه`) produced worse pronunciation results in generation; the plain-alif forms gave correct results. The doubled-lam pattern otherwise matches the divine name, so this exception must be applied explicitly or the rule above will silently convert it.
  - **Status: confirmed by listening (Oct 2026).** All other doubled-lam words (الليل، اللعن، اللحز، الذي، التي…) keep the Uthmani rewrite unchanged.

**b. Hidden mad in problem words (e.g. هذا, ذلك, أولئك, لكن — examples, not an exhaustive list).** Any word where the model risks dropping the mad because it's an elided mad rather than a full written alif gets flagged wherever it occurs in the poem. Workflow: collect every occurrence in `baseline.md`'s phonetic fix list first (documentation only, not a decision point — see Baseline Checkpoint above), then write it in Uthmani orthography in the lyrics box by default, automatically. Examples: `هَـٰذَا`, `ذَٰلِكَ`, `أُو۟لَـٰئِكَ`, `لَـٰكِنْ`. If it's not one of these examples, the same pattern (elided/hidden mad) is the test for whether a word belongs in this sub-rule.
- **If a generated take still glitches on a specific occurrence despite the Uthmani spelling:** fix that one segment locally by spelling it as it's actually pronounced (e.g. `لاكن`) — a normal Phase 6.5 correction. This does not roll back the standing rule for the rest of the poem.

**Status: both sub-rules are standing rules, applied unconditionally.** Neither requires a per-occurrence spot-check or listening confirmation before applying it — both are default formatting steps applied the same way every time a matching word appears.

### Waw al-fariqa in "عمرو" read as a spoken letter

**Rule:** drop the silent waw from the lyrics-box version of the word (keep it in the reference text) — write only `عَمْرٍ`/`عَمْرٌ` per the correct i'rab.
**Why:** the waw is a purely orthographic marker with no sound of its own; the model sometimes reads it as spoken (e.g. "Amro" instead of "Amrin"), dropping the tanwin in the process.
**Status: unconfirmed** — needs an A/B test (with/without the waw) before blanket application.

### High-Frequency Sizzle & Digital Aliasing

**Rule:** avoid combining continuous aggressive distortion cues (e.g. a `surging distorted guitars`-type tag) with dark/intense moods in high-density lyric sections. Prefer `swells` and `muted guitars` in verses, and give dense sections enough breathing room (see the Phase 1 mix-balance note).
**Why:** stacking heavy distortion cues into a compressed timeframe is associated with an audible high-frequency buzzing/sizzling artifact (roughly the 4kHz–8kHz band) that can mask vocal presence.
**Status: unconfirmed** — based on a small number of listening comparisons, not an isolated controlled A/B test. Treat as a preventive guideline and spot-check before promoting to confirmed.

### End-of-hemistich wasl read as waqf, swallowing the tanwin

**Nature of the issue: caution/spot-check only, not a formatting rule.** It is intermittent and does **not** track a single grammatical marker, so no blanket layout fix (e.g. "always merge sadr+ajuz") should be derived from it. Don't restructure the lyrics-box layout (standard two-line, or phrase cells per Phase 5, rule 7a) because of it — most sadr/ajuz boundaries, including many ending in tanwin, generate correctly.

**Example — Mu'allaqat Antara ibn Shaddad (confirmed glitch):** `فِيهَا اثْنَتَانِ وَأَرْبَعُونَ حَلُوبَةً` / `سُودًا كَخَافِيَةِ الْغُرَابِ الْأَسْحَمِ` — the model paused after `حَلُوبَةً`, dropping the tanwin, although `سُودًا` is its direct continuing description. Across the poem's ~54 verses it was heard only a handful of times, not on every tanwin-ending sadr.

**Existing mitigation:** the `...` melismatic marker at the end of every ajuz (Phase 5) pushes the model toward sustain rather than a hard stop. Merging sadr+ajuz onto one line is **not** a standing tool: it backfired on khafif (the singer rushed — use phrase cells, rule 7a) and can overload long meters.

**Baseline-stage handling:** every tanwin-ending sadr is flagged on the `baseline.md` watch-list (see "Baseline Checkpoint") purely as a notice — no formatting change by default. Listen on the test clip, and do a surgical Phase 6.5 fix only if the glitch is unambiguously confirmed; log the occurrence (word + verse) with the project's other per-occurrence notes.

**Status: unconfirmed, intermittent, and now less of a problem.** With the LoRA trained on selected data it is rarer; the remaining cases mostly come from leaked uncurated training data and are the minority. The model's pronunciation of tanwin still can't be guaranteed, and no rule is set either way.

---

## Quick Checklist (per new poem)

- [ ] Full, fully-diacritized text in hand — confirmed with the user whether they're supplying it (verified, proceed directly) or want it searched (never assumed silently, never auto-searched without asking)
- [ ] No split-word (tadwir) verses left divided across the (sadr, ajuz) pair — each such word attached whole to one hemistich
- [ ] Poem length checked: short poem (~15 verses or less) → single section, no thematic split (Phase 1 special case); otherwise → thematic section map built from pivot verses
- [ ] One maqam per section from the fixed set (Hijaz, Nahawand, Ajam, Kurd), with a deliberate arc
- [ ] `baseline.md` compiled (section/maqam table + phonetic fix list — standing-rule conversions like the doubled-lam and hidden-mad Uthmani rewrites logged for documentation, remaining per-occurrence fixes like waw al-fariqa logged as judgment calls — + tanwin-sadr watch-list) and approved by the user — **never skipped**, even for short/obvious poems — before any lyrics engineering or JSON generation starts
- [ ] Shared 12–14 sung-unit target set per section; shortfall padded via the section's own strongest couplet as `[Chorus]`
- [ ] Any section (short poem or short section of a long poem) at risk of feeling rushed: Chorus repeat used as the default breathing tool first; verse-block splitting and Instrumental Interlude/Break kept as optional fallbacks, not routine additions
- [ ] Generation preset (`docs/generation-defaults.md`) set once and never changed — actual values logged per project (the manifest), not assumed from a prior project
- [ ] Test clip approved per section before full render
- [ ] Lyrics box: `///***///` → anchor Intro (no vocal-quality word, no hum) → vocal-quality anchored once per section (never repeated/escalated) → sparse instrument tags at real pivots only, sustain/build verbs only → maqam named once, at the main pivot tag only → line layout (phrase cells if rushing shows up, rule 7a) → melismatic `...` (with rhyme-vowel extension) → buffer-in/out (same segmentation) → Outro keeps the full 3-part schema
- [ ] Style prompt: the base prompt from `docs/base-prompt.md` (positive only, no exclude list), with `backing vocals` kept right after `call and response`
- [ ] Divine name (لفظ الجلالة) written with plain alif in every form (`اللَّهُ`، `بِاللَّهِ`…), never `ٱللَّه` — exception to the doubled-lam Uthmani rewrite; verified by searching the final JSON
- [ ] `mood` field present per section in the output JSON, max 4 English tags
- [ ] Every tag checked against `[Section | vocal quality | instrumentation]`, kept to a short phrase
- [ ] No intensity/directional adjectives in section headers; no `hit`/`crash`/`slam`/`smash`, and no `surge`, in any instrument tag
- [ ] `[Verse 1]` instrumentation checked: no explicit distorted/overdriven guitar — muted/clean/sparse only
- [ ] Dense sections checked for enough breathing room to support the vocal-forward mix
- [ ] Take log kept for every approved section, with actual settings and duration (not assumed from another project)
- [ ] Post-generation lyric errors fixed via the repair guides (Phase 6.5), not a straight regeneration
- [ ] Test-clip review includes a spot-check for wasl-read-as-waqf on tanwin-ending sadr lines (intermittent — not a formatting rule; fix via Phase 6.5 if it recurs)
- [ ] Rushed/hurried delivery on a test clip (as heard on khafif)? Try phrase cells (rule 7a) rather than merging hemistichs
- [ ] Full front-to-back listen for drift before final export
