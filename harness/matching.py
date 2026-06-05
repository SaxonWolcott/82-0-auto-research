"""Lineup feasibility via bipartite matching (reference doc Sec.3.3-3.4). FIXED.

Position has no effect on score; it is purely a feasibility constraint. Because
swaps are unlimited with an empty slot as scratch space (Sec.3.4), the *order* /
*slot assignment* during the draft is irrelevant -- the only real constraint is
that the chosen SET of players admits a perfect matching to the five distinct
slots PG/SG/SF/PF/C (Hall's condition).

So the engine tracks the set of chosen players and asks two questions:

* :func:`can_complete_lineup` -- can the roster (optionally plus a candidate) still
  be assigned distinct eligible slots? (a max matching that covers everyone)
* :func:`is_valid_final` -- do the final five admit a *perfect* matching?
"""

from __future__ import annotations

from typing import Sequence

from .data import POSITIONS


def _max_matching(players: Sequence) -> int:
    """Size of the maximum bipartite matching between players and the 5 slots.

    Simple Kuhn augmenting-path algorithm; the graph is at most 5x5 so this is
    trivially fast. Each player connects to the slots in its ``positions``.
    """
    slot_to_player: dict[str, int] = {}

    def try_assign(i: int, visited: set[str]) -> bool:
        for slot in players[i].positions:
            if slot in POSITIONS and slot not in visited:
                visited.add(slot)
                holder = slot_to_player.get(slot)
                if holder is None or try_assign(holder, visited):
                    slot_to_player[slot] = i
                    return True
        return False

    matched = 0
    for i in range(len(players)):
        if try_assign(i, set()):
            matched += 1
    return matched


def can_complete_lineup(roster: Sequence, candidate=None) -> bool:
    """True iff roster (+candidate) can still be extended to a full valid lineup.

    Necessary-and-sufficient gate during the draft: the current players must all
    be assignable to distinct eligible slots (max matching == count). If they
    are, the remaining empty slots stay open for future picks.
    """
    players = list(roster)
    if candidate is not None:
        players = players + [candidate]
    n = len(players)
    if n > len(POSITIONS):
        return False
    return _max_matching(players) == n


def is_valid_final(players: Sequence) -> bool:
    """True iff exactly five players admit a perfect matching to all five slots."""
    return len(players) == len(POSITIONS) and _max_matching(players) == len(POSITIONS)
