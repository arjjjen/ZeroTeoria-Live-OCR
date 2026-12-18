"""Basic-strategy hint from the two OCR values (multi-deck, S17, DAS, late surrender).

The player value is only a total, so pairs and optional actions are reported as
conditional alternatives in the context text.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Hint:
    action: str
    context: str


def parse_player(s):
    s = str(s).strip()
    if re.fullmatch(r"[0-9]{1,2}", s):
        n = int(s)
        return (n, False) if 4 <= n <= 31 else None
    if re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}", s):
        lo, hi = map(int, s.split("/"))
        if 2 <= lo <= 11 and hi == lo + 10:
            return hi, True
    return None


def parse_dealer(s):
    s = str(s).strip()
    if s in ("1/11", "A"):
        return 11
    if s in tuple(map(str, range(2, 11))):
        return int(s)
    return None


def hint(bank, player):
    if bank == "—" and player == "—":
        return Hint("IN ATTESA", "Attendo due letture OCR.")
    if "—" in (bank, player):
        return Hint("LETTURA PARZIALE", "Manca un indicatore: nessuna ipotesi.")
    p = parse_player(player)
    d = parse_dealer(bank)
    if p is None:
        return Hint("NON DETERMINABILE", "Formato della mano non valido.")
    t, soft = p
    if t > 21:
        return Hint("SBALLATO", "Totale oltre 21, se la lettura appartiene alla mano.")
    if t == 21:
        return Hint("21", "Totale 21; non implica blackjack naturale.")
    if d is None:
        return Hint("NON DETERMINABILE", "Serve la singola carta scoperta del banco.")
    if soft:
        fallback = "STAI" if t >= 19 or (t == 18 and d <= 8) else "PESCA"
        double = (
            (t in (13, 14) and 5 <= d <= 6)
            or (t in (15, 16) and 4 <= d <= 6)
            or (t in (17, 18) and 3 <= d <= 6)
        )
        if t == 12:
            return Hint("DIVIDI", "Se A+A e divisione ammessa; altrimenti PESCA.")
    else:
        fallback = (
            "STAI"
            if t >= 17 or (t == 12 and 4 <= d <= 6) or (13 <= t <= 16 and 2 <= d <= 6)
            else "PESCA"
        )
        double = (t == 9 and 3 <= d <= 6) or (t == 10 and d <= 9) or (t == 11 and d <= 10)
        # A total does not identify a pair: splits only appear in the context text.
        pair = t // 2 if t % 2 == 0 else 0
        split = (
            pair == 8
            or (pair in (2, 3, 7) and 2 <= d <= 7)
            or (pair == 4 and 5 <= d <= 6)
            or (pair == 6 and 2 <= d <= 6)
            or (pair == 9 and (2 <= d <= 6 or 8 <= d <= 9))
        )
        if split:
            if t == 16 and d >= 9:
                return Hint(fallback, "Se 8+8: DIVIDI; altrimenti RESA se ammessa.")
            return Hint(fallback, f"Se coppia {pair}+{pair} e divisione ammessa: DIVIDI.")
        if (t == 16 and d >= 9) or (t == 15 and d == 10):
            return Hint("RESA", f"Solo se ammessa nella mano iniziale; altrimenti {fallback}.")
    if double:
        return Hint("RADDOPPIA", f"Solo se ammesso; altrimenti {fallback}.")
    return Hint(fallback, "Ipotesi S17; carta scoperta e turno non verificati.")
