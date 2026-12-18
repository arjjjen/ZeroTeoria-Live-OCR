"""Reference basic-strategy table and fixed synthetic hands used by the Strategy Lab."""

import random
import tkinter as tk

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
ACTIONS = {
    "H": "HIT / Pesca",
    "S": "STAND / Stai",
    "D": "DOUBLE / Raddoppia",
    "P": "SPLIT / Dividi",
    "R": "SURRENDER / Resa",
}


def value(rank):
    return 11 if rank == "A" else 10 if rank in ("J", "Q", "K") else int(rank)


def info(cards):
    total = sum(map(value, cards))
    aces = cards.count("A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0, len(cards) == 2 and value(cards[0]) == value(cards[1])


def decision(cards, dealer):
    """Initial decisions only: 4–8 decks, S17, DAS, late surrender, peek complete."""
    t, soft, pair = info(cards)
    d = value(dealer)
    p = value(cards[0]) if pair else 0
    if t >= 21:
        return "S"
    if not soft and p != 8 and ((t == 16 and d >= 9) or (t == 15 and d == 10)):
        return "R"
    if pair and (
        p in (8, 11)
        or (p in (2, 3, 7) and 2 <= d <= 7)
        or (p == 4 and 5 <= d <= 6)
        or (p == 6 and 2 <= d <= 6)
        or (p == 9 and (2 <= d <= 6 or 8 <= d <= 9))
    ):
        return "P"
    if soft:
        if (
            (t in (13, 14) and 5 <= d <= 6)
            or (t in (15, 16) and 4 <= d <= 6)
            or (t in (17, 18) and 3 <= d <= 6)
        ):
            return "D"
        return "S" if t >= 19 or (t == 18 and d <= 8) else "H"
    if (t == 9 and 3 <= d <= 6) or (t == 10 and d <= 9) or (t == 11 and d <= 10):
        return "D"
    return "S" if t >= 17 or (t == 12 and 4 <= d <= 6) or (13 <= t <= 16 and 2 <= d <= 6) else "H"


class Session:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.count = 0
        self.correct = 0
        self.answered = True
        self.cards = None
        self.dealer = None

    def next(self):
        if self.count >= 20 or not self.answered:
            return False
        while True:
            self.cards = [self.rng.choice(RANKS), self.rng.choice(RANKS)]
            self.dealer = self.rng.choice(RANKS)
            if info(self.cards)[0] != 21:
                break
        self.answered = False
        return True

    def answer(self, action):
        if self.answered or action not in ACTIONS or (action == "P" and not info(self.cards)[2]):
            return None
        best = decision(self.cards, self.dealer)
        self.count += 1
        self.correct += int(action == best)
        self.answered = True
        return best


# (cards, dealer upcard, expected action); expected values are written by hand, not by decision().
FIXTURES = (
    (("10", "9"), "6", "S"),
    (("8", "8"), "10", "P"),
    (("5", "6"), "6", "D"),
    (("10", "2"), "2", "H"),
    (("10", "6"), "10", "R"),
    (("A", "7"), "6", "D"),
    (("A", "7"), "2", "S"),
    (("A", "7"), "9", "H"),
    (("A", "A"), "A", "P"),
    (("9", "9"), "7", "S"),
    (("10", "2"), "4", "S"),
    (("5", "6"), "A", "H"),
    (("4", "4"), "5", "P"),
    (("4", "4"), "4", "H"),
    (("2", "3"), "6", "H"),
    (("6", "3"), "3", "D"),
    (("10", "5"), "10", "R"),
    (("10", "5"), "9", "H"),
    (("A", "2"), "5", "D"),
    (("A", "2"), "4", "H"),
    (("7", "7"), "7", "P"),
    (("7", "7"), "8", "H"),
    (("A", "8"), "6", "S"),
    (("5", "5"), "9", "D"),
)
ITALIAN = {"H": "PESCA", "S": "STAI", "D": "RADDOPPIA", "P": "DIVIDI", "R": "RESA"}
COLORS = {"H": "#1d4ed8", "S": "#166534", "D": "#7c3aed", "P": "#a16207", "R": "#9f1239"}


class Demo:
    def __init__(self):
        self.index = 0
        self.results = []

    def step(self):
        if self.index >= len(FIXTURES):
            return None
        from time import perf_counter

        cards, dealer, expected = FIXTURES[self.index]
        start = perf_counter()
        actual = decision(list(cards), dealer)
        ms = (perf_counter() - start) * 1000
        self.index += 1
        row = {
            "case": self.index,
            "cards": list(cards),
            "dealer": dealer,
            "expected": expected,
            "actual": actual,
            "passed": actual == expected,
            "decision_ms": round(ms, 5),
        }
        self.results.append(row)
        return row

    def report(self):
        return {
            "scope": "synthetic_initial_hands_only",
            "profile": "4-8 decks; S17; DAS; late surrender; peek complete",
            "cases": len(FIXTURES),
            "completed": len(self.results),
            "passed": sum(r["passed"] for r in self.results),
            "results": self.results,
        }
