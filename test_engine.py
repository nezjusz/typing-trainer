import tempfile
import unittest
from pathlib import Path

from engine import LINE_CHARS, Scores, Session
from words import WORDS


class Tests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.s = Session("Polski", 60, clock=lambda: self.now)

    def test_perfect_line(self):
        n, following = len(self.s.target), self.s.next_target
        self.assertLessEqual(n, LINE_CHARS)
        for c in self.s.target:
            self.s.type(c)
        self.assertEqual((self.s.typed, self.s.target), ("", following))
        self.now = 60
        self.assertTrue(self.s.finished)
        self.assertEqual((self.s.wpm, self.s.accuracy), (round(n / 5), 100))
        self.s.type("x")
        self.assertEqual(self.s.typed, "")

    def test_every_language(self):
        for name, words in WORDS.items():
            self.assertGreater(len(words), 80, name)
            for _ in range(50):
                line = Session(name, 60).target
                self.assertTrue(20 < len(line) <= LINE_CHARS, (name, line))

    def test_mistake_and_backspace(self):
        self.s.type("#")
        self.s.backspace()
        self.s.type(self.s.target[0])
        self.assertEqual(self.s.accuracy, 50)

    def test_word_backspace(self):
        self.s.typed = "ab cd"
        self.s.backspace(word=True)
        self.assertEqual(self.s.typed, "ab ")
        self.s.backspace(word=True)
        self.assertEqual(self.s.typed, "")

    def test_scores(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            p = Path(d) / "s.json"
            self.assertTrue(Scores(p).add("Polski", 60, 40, 95))
            self.assertFalse(Scores(p).add("Polski", 60, 30, 95))
            self.assertEqual(Scores(p).matching("Polski", 60), [40, 30])
            p.write_text("{bad")
            self.assertEqual(Scores(p).items, [])
            self.assertTrue((Path(d) / "s.broken.json").exists())


if __name__ == "__main__":
    unittest.main()
