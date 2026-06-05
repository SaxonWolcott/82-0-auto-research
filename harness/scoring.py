"""Shipped 82-0 scoring (reference doc Sec.4). FIXED -- do not edit during research.

This is the formula the public game actually uses (``testMode = false``): a
weighted sum of the five players' raw box-score totals. Position is ignored.

Two subtleties matter and are easy to get wrong:

1. **Rounding.** The site is JavaScript and uses ``Math.round`` (round-half-UP
   toward +inf). Python's built-in ``round`` is banker's rounding
   (round-half-to-even). We use :func:`js_round` everywhere to match the site to
   the decimal. Getting this wrong silently shifts mean wins and breaks
   comparison with the published validation targets.

2. **The steals/blocks term is NOT additive.** ``adjSPG = 5 * mean(nonzero spg)``
   couples players together: a player's marginal defensive contribution depends
   on how many teammates already have a nonzero value. Never assume an "additive
   pick value" is exact for the defensive terms -- recompute the whole team.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

# Sec.4.1 constants.
WEIGHTS = {"ppg": 0.46, "rpg": 0.25, "apg": 0.18, "spg": 0.07, "bpg": 0.04}
DENOMS = {"ppg": 133.4, "rpg": 39.7, "apg": 29.3, "spg": 6.1, "bpg": 3.2}

# 82-0 (perfect season) requires teamOvr >= 110.
PERFECT_OVR = 110.0
GAME_LENGTH = 82


def js_round(x: float) -> int:
    """Replicate JavaScript ``Math.round`` (round half up toward +infinity)."""
    return math.floor(x + 0.5)


def adj_defensive(values: Iterable[float]) -> float:
    """Sec.4.3 ``adjustSpgBpg``: ``5 * mean(values that are > 0)``; 0 if none.

    Players with a zero/null value are excluded from the mean (then effectively
    imputed the team average). This is the coupling that makes the defensive
    terms non-additive.
    """
    nonzero = [v for v in values if v > 0]
    if not nonzero:
        return 0.0
    return 5.0 * (sum(nonzero) / len(nonzero))


def team_ovr(players: Sequence) -> float:
    """Team OVR (Sec.4.2), rounded to 1 decimal with JS rounding.

    ``players`` may be any objects exposing ``.ppg/.rpg/.apg/.spg/.bpg`` floats
    (both :class:`harness.data.PlayerRecord` and
    :class:`harness.view.OfferedPlayer` qualify).
    """
    sum_ppg = sum(p.ppg for p in players)
    sum_rpg = sum(p.rpg for p in players)
    sum_apg = sum(p.apg for p in players)
    adj_spg = adj_defensive([p.spg for p in players])
    adj_bpg = adj_defensive([p.bpg for p in players])

    raw = (
        sum_ppg / DENOMS["ppg"] * WEIGHTS["ppg"]
        + sum_rpg / DENOMS["rpg"] * WEIGHTS["rpg"]
        + sum_apg / DENOMS["apg"] * WEIGHTS["apg"]
        + adj_spg / DENOMS["spg"] * WEIGHTS["spg"]
        + adj_bpg / DENOMS["bpg"] * WEIGHTS["bpg"]
    )
    return js_round(100 * raw * 10) / 10


def wins_from_ovr(ovr: float) -> int:
    """Sec.4.4: ``wins = round(82 * min(ovr/110, 1) ** 1.15)``."""
    return js_round(GAME_LENGTH * min(ovr / PERFECT_OVR, 1.0) ** 1.15)


def losses_from_wins(wins: int) -> int:
    return GAME_LENGTH - wins


# Win -> grade table (Sec.4.4, first match wins; descending by min wins).
_GRADE_TABLE = (
    (80, "S", "PERFECT"),
    (72, "A+", "HISTORIC"),
    (62, "A", "DYNASTY"),
    (57, "B", "CONTENDER"),
    (50, "C", "PLAYOFF"),
    (40, "D", "LOTTERY"),
    (0, "F", "TANKING"),
)


def grade_from_wins(wins: int) -> tuple[str, str]:
    """Return ``(grade, label)`` for a win total."""
    for min_wins, grade, label in _GRADE_TABLE:
        if wins >= min_wins:
            return grade, label
    return "F", "TANKING"
