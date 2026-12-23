# Craft reference

Measured from 177 Suno songs rated 5/5 by the user (classical Arabic poems, symphonic rock-orchestral ballad style), transcribed by SheetSage2. Treat numbers as typical ranges, not laws. The transcription may miss sustains, ornaments and microtones. Every style prompt asked for 110 BPM and deep male vocals, so follow the new style prompt where it differs.

## Form and time
- Most common map: intro, verse, chorus, interlude, verse, chorus, outro. Variants: verse-chorus-verse-chorus, sometimes a bridge or short pre-chorus.
- Section length (median): intro 20 s, verse 40 s, chorus 35 s, interlude 15 s, outro 12 s. Songs run 3:00-6:00.
- Gap between sung lines: median 2.2 s (middle half 1.7-2.8 s).
- The instrument holds the tune 30-43% of the time, takes turns with the voice, and fills only some of the gaps. Others stay empty.

## Tempo and note values
- Transcribed tempo clusters near 68 and near 110. At 110 most syllables are 2 units, then 4. At slow tempo they are mostly 1 and 2 units. In seconds it is about the same: 0.25 s a quick syllable, 0.5 s a weighted one.
- Line-final notes are transcribed short. The style prompts ask for sustained phrase endings, so lengthen the rhyme on purpose (this is judgment, not data).
- About 60% of note starts fall off the beat. Lines begin at many different points in the bar.
- Repeated poem lines are almost never note-for-note identical. No two lines in a song shared an exact rhythm in the typical track.

## Pitch
- Motion: 33% same note, 52% step, 11% third, about 5% fourth or larger.
- One line spans about 7 semitones (up to 11). The whole song spans about 19.
- Written vocal range is about D4 to A5. That is score notation; male voices sound an octave lower (`--octave -1`).
- Verses sit lower, choruses about 2-4 semitones higher on average. Intros often begin low.
- A repeated couplet usually stays put with variation (64%) and sometimes returns about an octave higher (18%): a strong lift device.
- Line peak often comes early, then the line falls. The last three notes usually descend or hold. In a pair, the second half ends lower than the first (61%).
- Line endings: home note about a third of the time, otherwise mostly the 4th, 5th, or the notes next to home.

## A typical good line
Source rhythm at 109 BPM, rewritten in song-sheet units, for "kam nila tahta sanaha min sana qamari" (pattern --u-uu---u-uu-):

`@4.5 C4:2 Ab4:4 Ab4:2 Ab4:4 G4:2 F4:2 F4:2 Ab4:2 Bb4:1 +Ab4:1 G4:2 F4:4 G4:1 +F4:1 F4:2 Eb4:6`

Notice the pickup, the leap into the line, the plateau on the important word, the uneven 4-2 lilt, two small ornaments and the fall at the end. Learn the moves; do not copy the notes.

## Scales
The transcriptions of songs labelled ajam, hijaz, kurd and nahawand all use the same notes (ordinary natural minor). That is either the transcriber smoothing them or Suno not producing the maqam. So do not learn maqam intervals from that data. Rule: if the style asks for no maqam, use natural minor, which matches what the user liked. If it names one, use the scale below (shown with D as home unless noted) and make its special interval heard early and at cadences.

| Name | Notes | key: | Colour |
|---|---|---|---|
| Minor / Nahawand | D E F G A Bb C D (C# near a final cadence) | Dm | solemn, lyrical |
| Kurd | D Eb F G A Bb C D | Dm | grave, intimate |
| Hijaz | D Eb F# G A Bb C D | Gm | longing, majestic (step Eb to F# is the signature) |
| Ajam (home F) | F G A Bb C D E F | F | bright, triumphant |

Bayati, Rast, Saba and Sikah need quarter tones, which the YuE2 native dialect cannot write. If the style names one, use the nearest option (Bayati: Kurd; Rast: Ajam; Saba: Kurd with a lowered 4th, Gb; Sikah: Ajam centred on its 3rd) and tell the user in plain words that this is an approximation.
