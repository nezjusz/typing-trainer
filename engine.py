"""Typing logic and score storage (no GTK here, so it is easy to test)."""
import json
import random
import time
import unicodedata
from collections import Counter
from pathlib import Path

LINE_CHARS = 44  # longest line, including its final space

WEAK_LETTERS = 5  # how many letters practice mode focuses on
CHART_TESTS = 50  # most tests shown in the progress graph
MAX_RESULTS = 500  # older results are deleted, except best scores
RECENT_TESTS = 20  # older mistakes are forgotten, so practice follows progress



def load_words(folder):
    """Read every <language>.txt in the folder into {language: [words]}."""
    languages = {}
    for path in sorted(folder.glob("*.txt")):
        # NFC makes sure an accented letter is one character, as typed.
        text = unicodedata.normalize("NFC", path.read_text("utf-8-sig"))
        words = [w for w in dict.fromkeys(text.split()) if len(w) < LINE_CHARS]
        if words:
            languages[unicodedata.normalize("NFC", path.stem)] = words
    return languages


WORDS = load_words(Path(__file__).resolve().parent / "words")


class Session:
    """One timed test. The clock starts on the first key press."""

    def __init__(self, language, duration, clock=time.monotonic, rng=random,
                 weak=None):
        self.words, self.duration = WORDS[language], duration
        self.clock, self.rng = clock, rng
        self.weak = weak or {}  # letter -> importance, from Scores.weak_letters()
        self.seen, self.missed = Counter(), Counter()
        self.started = None
        self.keys = self.hits = self.done_correct = 0
        self.line_number = 0
        self.typed = ""
        self.target, self.next_target = self._make_line(), self._make_line()

    def _make_line(self):
        line = ""
        for word in self._shuffled():
            if len(line) + len(word) + 1 > LINE_CHARS:
                break
            line += word + " "
        return line

    def _shuffled(self):
        """All words in random order; words with weak letters tend to come first."""
        def key(word):
            weight = 0.1 + sum(self.weak.get(char, 0) for char in set(word))
            return self.rng.random() ** (1 / weight)
        return sorted(self.words, key=key, reverse=True)

    def _advance(self):
        self.target, self.next_target = self.next_target, self._make_line()
        self.typed = ""
        self.line_number += 1

    @property
    def elapsed(self):
        if self.started is None:
            return 0.0
        return min(self.clock() - self.started, self.duration)

    @property
    def remaining(self):
        return self.duration - self.elapsed

    @property
    def finished(self):
        return self.started is not None and self.remaining <= 0

    def _line_correct(self):
        return sum(a == b for a, b in zip(self.typed, self.target))

    def type(self, char):
        if self.finished:
            return
        if self.started is None:
            if char == " ":
                return
            self.started = self.clock()
        pos = len(self.typed)
        expected = self.target[pos]
        self.keys += 1
        self.hits += char == expected
        # One slip can shift everything after it, so only the first wrong
        # key in a row counts against a letter.
        if expected != " " and self.typed[-1:] == self.target[:pos][-1:]:
            self.seen[expected] += 1
            self.missed[expected] += char != expected
        self.typed += char
        if len(self.typed) == len(self.target):
            self.done_correct += self._line_correct()
            self._advance()

    def backspace(self, word=False):
        if self.finished:
            return
        if word:
            self.typed = self.typed[: self.typed.rstrip(" ").rfind(" ") + 1]
        else:
            self.typed = self.typed[:-1]

    @property
    def wpm(self):
        """Correct characters / 5 per minute, the usual definition."""
        if self.elapsed < 1:
            return 0
        return round((self.done_correct + self._line_correct()) / 5 / (self.elapsed / 60))

    @property
    def too_little(self):
        """True for a bumped key or an abandoned test: under 1 key per 3 seconds."""
        return self.keys * 3 < self.duration

    @property
    def letters(self):
        """Letter -> [times typed, times missed]."""
        return {char: [n, self.missed[char]] for char, n in self.seen.items()}

    @property
    def accuracy(self):
        """Percent of right key presses; 100 only when there were no mistakes."""
        if self.hits == self.keys:
            return 100
        return min(99, round(100 * self.hits / self.keys))


class Scores:
    def __init__(self, path):
        self.path, self.items = path, []
        if path.exists():
            try:
                self.items = json.loads(path.read_text("utf-8"))
            except ValueError:
                # Keep the damaged file instead of overwriting it.
                path.replace(path.with_suffix(".broken.json"))

    def matching(self, language, duration):
        return [s["wpm"] for s in self.items
                if (s["language"], s["duration"]) == (language, duration)
                and not s.get("practice")]

    def _trim(self):
        """Keep the file small: drop old results and letter counts no longer used."""
        best = {}
        for s in self.items:
            key = s["language"], s["duration"]
            if not s.get("practice") and (key not in best or s["wpm"] > best[key]["wpm"]):
                best[key] = s
        keep = {id(s) for s in self.items[-MAX_RESULTS:]} | {id(s) for s in best.values()}
        self.items = [s for s in self.items if id(s) in keep]

        newer = Counter()
        for s in reversed(self.items):
            newer[s["language"]] += 1
            if newer[s["language"]] > RECENT_TESTS:
                s.pop("letters", None)

    def history(self, language, duration):
        """The latest results to plot, oldest first, practice included."""
        return [s for s in self.items
                if (s["language"], s["duration"]) == (language, duration)][-CHART_TESTS:]

    def weak_letters(self, language):
        """The letters missed most often lately, mapped to importance (0 to 1]."""
        seen, missed = Counter(), Counter()
        for s in [s for s in self.items if s["language"] == language][-RECENT_TESTS:]:
            for char, (n, wrong) in s.get("letters", {}).items():
                seen[char] += n
                missed[char] += wrong
        # The +5 keeps one unlucky slip on a rare letter from dominating.
        rates = {char: n / (seen[char] + 5) for char, n in missed.items() if n}
        top = sorted(rates, key=rates.get, reverse=True)[:WEAK_LETTERS]
        return {char: rates[char] / rates[top[0]] for char in top}

    def add(self, language, duration, wpm, accuracy, letters=None, practice=False):
        """Save a result; return True if it is a new best (practice never is)."""
        best = max(self.matching(language, duration), default=0)
        self.items.append({"date": time.strftime("%Y-%m-%d %H:%M"), "language": language,
                           "duration": duration, "wpm": wpm, "accuracy": accuracy,
                           "letters": letters or {}, "practice": practice})
        self._trim()
        lines = ",\n".join(json.dumps(s, ensure_ascii=False) for s in self.items)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(f"[\n{lines}\n]\n", "utf-8")
        tmp.replace(self.path)
        return not practice and wpm > best
