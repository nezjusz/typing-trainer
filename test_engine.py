import random
import tempfile
import unittest
from pathlib import Path

from engine import (CHART_TESTS, LINE_CHARS, MAX_RESULTS, RECENT_TESTS, WORDS, Scores, Session,
                    load_words)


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
            self.assertGreater(len(words), 80, f"words/{name}.txt needs more than 80 words")
            for _ in range(50):
                line = Session(name, 60).target
                self.assertTrue(20 < len(line) <= LINE_CHARS, (name, line))

    def test_word_files(self):
        for path in (Path(__file__).parent / "words").glob("*.txt"):
            words = path.read_text("utf-8-sig").split()
            repeats = {w for w in words if words.count(w) > 1}
            self.assertFalse(repeats, f"{path.name} has repeated words")
            odd = [w for w in words if not w.isalpha()]
            self.assertFalse(odd, f"{path.name} should only have letters")

    def test_load_words(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            folder = Path(d)
            (folder / "Test.txt").write_text("\ufeffone two\r\n\r\none cafe\u0301\n", "utf-8")
            (folder / "Empty.txt").write_text("\n", "utf-8")
            (folder / "notes.md").write_text("ignored", "utf-8")
            self.assertEqual(load_words(folder), {"Test": ["one", "two", "caf\u00e9"]})

    def test_mistake_and_backspace(self):
        self.s.type("#")
        self.s.backspace()
        self.s.type(self.s.target[0])
        self.assertEqual(self.s.accuracy, 50)

    def test_missed_letters(self):
        self.s.target = "kot pies "
        for c in "kxxx":  # one slip, then everything is shifted
            self.s.type(c)
        self.assertEqual(self.s.letters, {"k": [1, 0], "o": [1, 1]})

    def test_practice_prefers_weak_letters(self):
        def share(weak):
            lines = [Session("English", 60, rng=random.Random(i), weak=weak).target
                     for i in range(200)]
            words = " ".join(lines).split()
            return sum("v" in w for w in words) / len(words)
        self.assertGreater(share({"v": 1.0}), 3 * share({}))

    def test_weak_letters(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            scores = Scores(Path(d) / "s.json")
            scores.items.append({"language": "Polski", "duration": 60, "wpm": 9, "accuracy": 9})
            self.assertEqual(scores.weak_letters("Polski"), {})
            letters = {"a": [20, 1], "z": [20, 10], "b": [9, 0]}
            self.assertFalse(scores.add("Polski", 60, 99, 90, letters, practice=True))
            self.assertEqual(scores.matching("Polski", 60), [9])
            weak = scores.weak_letters("Polski")
            self.assertEqual(list(weak), ["z", "a"])
            self.assertEqual(weak["z"], 1)
            self.assertEqual(scores.weak_letters("English"), {})

    def test_history(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            scores = Scores(Path(d) / "s.json")
            scores.add("Polski", 30, 1, 90)
            for wpm in range(CHART_TESTS + 5):
                scores.add("Polski", 60, wpm, 90, practice=wpm % 2 == 0)
            shown = [s["wpm"] for s in scores.history("Polski", 60)]
            self.assertEqual(shown, list(range(5, CHART_TESTS + 5)))

    def test_accuracy_is_not_rounded_up_to_100(self):
        self.s.keys, self.s.hits = 222, 221
        self.assertEqual(self.s.accuracy, 99)
        self.s.hits = 222
        self.assertEqual(self.s.accuracy, 100)

    def test_old_results_are_trimmed_but_bests_stay(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            path = Path(d) / "s.json"
            scores = Scores(path)
            scores.add("Polski", 60, 120, 99, {"z": [9, 9]})
            scores.add("Deutsch", 30, 40, 90, {"b": [9, 1]})
            scores.items += [{"date": "", "language": "Polski", "duration": 60, "wpm": 50,
                              "accuracy": 90, "letters": {"a": [9, 1]}, "practice": False}
                             for _ in range(MAX_RESULTS + 50)]
            scores.add("Polski", 60, 51, 90, {"a": [9, 1]})
            saved = Scores(path)
            self.assertEqual(len(saved.items), MAX_RESULTS + 2)
            self.assertEqual(max(saved.matching("Polski", 60)), 120)
            self.assertEqual(saved.matching("Deutsch", 30), [40])
            self.assertEqual(saved.items[-1]["wpm"], 51)
            self.assertEqual(list(saved.weak_letters("Polski")), ["a"])
            self.assertEqual(list(saved.weak_letters("Deutsch")), ["b"])
            self.assertEqual(sum("letters" in s for s in saved.items), RECENT_TESTS + 1)

    def test_too_little_typing(self):
        self.s.keys = 19
        self.assertTrue(self.s.too_little)
        self.s.keys = 20  # 60 second test
        self.assertFalse(self.s.too_little)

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
