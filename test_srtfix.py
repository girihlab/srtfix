import tempfile
import unittest
from pathlib import Path

from srtfix import Cue, clean, main, parse, shift, to_srt, to_vtt

SRT = "\ufeff1\r\n00:00:01,000 --> 00:00:03,500\r\nSalom\r\n\r\n2\r\n00:00:03,000 --> 00:00:05,000\r\nDunyo\r\n"


class Tests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse(SRT), [Cue(1000, 3500, "Salom"), Cue(3000, 5000, "Dunyo")])

    def test_messy_input(self):
        text = "0:01.5 --> 0:02.5\nA\n2\n00:00:03,000 -> 00:00:04,000\nB\n\nB2\n"
        self.assertEqual(parse(text), [Cue(1500, 2500, "A"), Cue(3000, 4000, "B\nB2")])

    def test_vtt_notes_are_ignored(self):
        text = "WEBVTT\n\nNOTE hidden\n\nintro\n00:01.000 --> 00:02.000 align:start\n<v Ali>Hi <i>there</i>\n"
        cues = parse(text)
        self.assertEqual(len(cues), 1)
        self.assertIn("\nHi <i>there</i>\n", to_srt(cues))

    def test_only_vtt_tags_are_removed(self):
        text = "10 < 20 > 5 <c.red>x</c> <00:00:01.500><font color=red>y</font>"
        self.assertIn("\n10 < 20 > 5 x <font color=red>y</font>\n", to_srt([Cue(0, 1, text)]))

    def test_shift(self):
        self.assertEqual(shift([Cue(0, 1000, "a"), Cue(500, 3000, "b")], -1000), [Cue(0, 2000, "b")])

    def test_clean(self):
        self.assertEqual(clean([Cue(3000, 4000, "b"), Cue(1000, 3500, "a"), Cue(1, 2, ""), Cue(9, 5, "x")], 100),
                         [Cue(1000, 2900, "a"), Cue(3000, 4000, "b")])

    def test_round_trip(self):
        cues = [Cue(3_661_001, 3_662_000, "x\ny")]
        self.assertEqual(parse(to_srt(cues)), cues)
        self.assertEqual(parse(to_vtt(cues)), cues)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d, "a.srt"), Path(d, "b.vtt")
            src.write_text(SRT, encoding="utf-8")
            self.assertEqual(main([str(src), str(dst), "--shift", "1"]), 0)
            self.assertIn("00:00:02.000 --> 00:00:04.000", dst.read_text(encoding="utf-8"))
            with self.assertRaises(SystemExit):
                main([str(src), str(dst)])


if __name__ == "__main__":
    unittest.main()
