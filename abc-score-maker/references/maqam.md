# Maqam settings for the blueprint

These are simplified ascending scales, enough to write a melody guide. Real practice varies by
region and by phrase direction, so write passing changes inline (`=B`, `_d`).

| Maqam | Tonic | `key:` | `alter:` | Notes from the tonic | Character |
|---|---|---|---|---|---|
| Ajam | C | `C` | | C D E F G A B | bright, proud |
| Ajam | Bb | `Bb` | | B♭ C D E♭ F G A | same, lower |
| Rast | C | `C` | `_/E _/B` | C D E½ F G A B½ | dignified; often B♭ descending |
| Bayati | D | `Dmin` | `_/E` | D E½ F G A B♭ C | warm, earthy; common in Khaliji |
| Sikah | E½ | `C` | `_/E _/B` | E½ F G A B½ C D | devotional |
| Huzam | E½ | `C` | `_/E _A` | E½ F G A♭ B C D | intense longing |
| Saba | D | `Dmin` | `_/E _G` | D E½ F G♭ A B♭ C | grief; upper d is flat, write `_d` |
| Hijaz | D | `Gmin` | `^F` | D E♭ F♯ G A B♭ C | yearning |
| Nahawand | C | `Cmin` | | C D E♭ F G A♭ B♭ | tender, minor; `=B` rising to C |
| Kurd | D | `Dphr` | | D E♭ F G A B♭ C | soft, modern |
| Nikriz | C | `Cdor` | `^F` | C D E♭ F♯ G A B♭ | exotic, tense |

Writing tips:

- The maqam is heard through its lower jins. Start and end phrases on the tonic or the fifth
  (Rast, Ajam) or fourth (Bayati, Saba), and pass through the characteristic notes early.
- `alter:` applies to a letter in every octave. For a change in one octave only, write it inline.
- Do not tie a quarter-tone note across a barline; `abc2midi` restrikes it.

## Chords for the harmonic skeleton

Write a looping progression in the blueprint header (`progression: Dm | Bb | F | C`) or per
section (`chords:`). `abc2midi` turns chord symbols into a quiet chord/bass accompaniment.

- Choose triads whose notes lie inside the maqam, usually stability tonic + colour chord +
  tension/cadence chord, then resolve to the tonic.
- Kurd (D): `Dm, Gm, F, Bb, C` fit the scale (avoid chords with E natural or C#; `A` is not
  diatonic, use `Am` or `C`/`Gm` for motion). Example loop: `Dm | Bb | F | C`.
- Nahawand (C): `Cm, Fm, Gm, Ab, Bb, Eb` fit; example `Cm | Ab | Eb | Bb`.
- Hijaz (D): `D` (major, D-F#-A), `Gm`, `Cm`, `Bb` fit the altered scale; avoid chords with a
  natural E or B.
- Ajam (C or Bb): ordinary diatonic triads (`C F G Am Dm`, or `Bb Eb F Gm Cm`).
- **Quarter-tone maqamat** (Rast, Bayati, Sikah, Huzam, Saba, Nikriz): standard chord symbols are
  equal-tempered and can clash with the half-flat degree. Avoid chords containing the altered
  degree (e.g. the 3rd/7th in Rast/Bayati); prefer triads on unaltered degrees or a simple `-`
  (no chord) on those bars. The melody still carries the maqam.
