"""Run with: python -m unittest discover -s scripts"""
import unittest

from abc_core import ScoreError, attacks, key_signature, parse_fragment
from prosody import parse_lyrics, syllabify


def count(line):
    return len(syllabify(line))


class Prosody(unittest.TestCase):
    def test_article_and_wasl(self):
        self.assertEqual([s for s, _ in syllabify("يَا أَيُّهَا الْمُغْتَابُنَا")],
                         ["yaa", "'ay", "yu", "hal", "mugh", "taa", "bu", "naa"])

    def test_sun_letter_after_vowel(self):
        self.assertEqual([s for s, _ in syllabify("مَحَاسِنُهَا ٱلَّتِي")][-3:], ["hal", "la", "tii"])

    def test_tanween_and_proclitic(self):
        self.assertEqual(count("كَعْبًا وَنَهْدَا"), 5)
        self.assertEqual(count("فَاعْلَمْ"), 2)

    def test_style_prompt_is_separated(self):
        style, sections = parse_lyrics("epic, oud\n\nLyrics:\n---\n[Verse 1 | x]\nيَا لَيْلُ\n")
        self.assertEqual((style, sections[0].name), ("epic, oud", "Verse 1"))


class Abc(unittest.TestCase):
    def test_slur_and_tie_are_one_slot(self):
        sig = key_signature("C")
        self.assertEqual(attacks([n for n in parse_fragment("(C D) E- | E F", sig) if n != "|"]), 3)

    def test_keys(self):
        self.assertEqual(key_signature("Dphr")[6], -1)
        self.assertRaises(ScoreError, key_signature, "H")


if __name__ == "__main__":
    unittest.main()


class BuilderRules(unittest.TestCase):
    BASE = """title: Rule test
meter: 4/4
unit: 1/16
tempo: 120
key: Dphr
progression: Dm | Bb | F | C
def motif = D2 A4 G4 F4 E2
def laz = @motif | E8 G4 A4 | @motif | E8 D8
[Intro]
lazima: @laz
[Verse 1]
text: يَا أَيُّهَا الْمُغْتَابُنَا
sing: z12 D4- | D4 A2 G2 F2 E1 F1 G2 A2
"""
    LYRICS = """Lyrics:
[Intro]
[Verse 1]
يَا أَيُّهَا الْمُغْتَابُنَا
"""

    def build(self, blueprint, lyrics=None):
        import tempfile
        from pathlib import Path
        from build_score import build
        with tempfile.TemporaryDirectory() as tmp:
            bp, ly = Path(tmp, "s.blueprint"), Path(tmp, "l.txt")
            bp.write_text(blueprint, encoding="utf-8")
            ly.write_text(lyrics or self.LYRICS, encoding="utf-8")
            return build(bp, ly)

    def test_default_unit_is_16th_and_chords_are_emitted(self):
        score = self.build(self.BASE.replace("unit: 1/16\n", ""))
        self.assertNotIn("unit is", " ".join(score.errors))
        self.assertEqual(score.meta["unit"], "1/16")
        abc = score.to_abc()
        self.assertIn("L:1/16", abc)
        self.assertIn('"Dm"z16', abc)
        self.assertIn('"Bb"D4', abc)

    def test_unit_8th_is_an_error(self):
        score = self.build(self.BASE.replace("unit: 1/16", "unit: 1/8"))
        self.assertTrue(any("unit is" in e for e in score.errors))

    def test_missing_harmony_is_an_error(self):
        score = self.build(self.BASE.replace("progression: Dm | Bb | F | C\n", ""))
        self.assertTrue(any("harmonic skeleton" in e for e in score.errors))

    def test_bad_chord_is_rejected(self):
        from build_score import ScoreError, parse_chords
        with self.assertRaises(ScoreError):
            parse_chords("Dm | nope!")
        self.assertEqual(parse_chords("Dm | Bb | Gm | -")[-1], "-")

    def test_section_chords_override_progression(self):
        blueprint = self.BASE.replace(
            "[Verse 1]\n", "[Verse 1]\nchords: Gm | Dm\n")
        score = self.build(blueprint)
        abc = score.to_abc()
        self.assertIn('"Gm"z12', abc)
        self.assertIn('"Dm"D4', abc)

    def test_scalar_fill_is_an_error(self):
        blueprint = self.BASE + "\n[Interlude]\nfill: z8 D2 E2 F2 G2\n"
        score = self.build(blueprint)
        self.assertTrue(any("straight scale run" in e for e in score.errors))

    def test_copy_does_not_share_item_positions(self):
        blueprint = self.BASE + "\n[Verse 2]\ncopy: Verse 1\n"
        lyrics = self.LYRICS + "[Verse 2]\nيَا أَيُّهَا الْمُغْتَابُنَا\n"
        score = self.build(blueprint, lyrics)
        starts = [item.start for _, _, item, _ in score.timeline if item.role == "sing"]
        self.assertEqual(len(starts), 2)
        self.assertNotEqual(starts[0], starts[1])
