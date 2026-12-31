"""Typing logic and score storage (no GTK here, so it is easy to test)."""
import json
import random
import time

from words import WORDS

LINE_CHARS = 44  # longest line, including its final space


class Session:
    """One timed test. The clock starts on the first key press."""

    def __init__(self, language, duration, clock=time.monotonic, rng=random):
        self.words, self.duration = WORDS[language], duration
        self.clock, self.rng = clock, rng
        self.started = None
        self.keys = self.hits = self.done_correct = 0
        self.line_number = 0
        self.typed = ""
        self.target, self.next_target = self._make_line(), self._make_line()

    def _make_line(self):
        line = ""
        for word in self.rng.sample(self.words, len(self.words)):
            if len(line) + len(word) + 1 > LINE_CHARS:
                break
            line += word + " "
        return line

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
        self.keys += 1
        self.hits += char == self.target[len(self.typed)]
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
    def accuracy(self):
        return round(100 * self.hits / self.keys) if self.keys else 100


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
                if (s["language"], s["duration"]) == (language, duration)]

    def add(self, language, duration, wpm, accuracy):
        """Save a result; return True if it is a new best."""
        best = max(self.matching(language, duration), default=0)
        self.items.append({"date": time.strftime("%Y-%m-%d %H:%M"), "language": language,
                           "duration": duration, "wpm": wpm, "accuracy": accuracy})
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(self.path)
        return wpm > best
