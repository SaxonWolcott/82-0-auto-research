"""The game engine: offer generation, skip mechanics, the game driver. FIXED.

Implements reference doc Sec.3 (mechanics) and drives a full 5-round game given
a policy module. The engine owns all randomness and all game state, validates
every action a policy returns (keeping the policy honest), and never leaks the
full dataset into the policy view.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional, Sequence

from .data import PlayerRecord
from .matching import can_complete_lineup, is_valid_final
from .scoring import team_ovr, wins_from_ovr
from .view import Action, Knobs, PolicyView, assert_scalar_knobs, to_offered

ROUNDS = 5
_MAX_DRAW_ATTEMPTS = 100  # guard against a degenerate all-players-taken draw

Pair = tuple[str, str]


@dataclass(frozen=True)
class GameResult:
    wins: int
    ovr: float
    perfect: bool  # 82-0
    dnf: bool  # could not form a valid 5-position lineup (expected ~never)
    roster_ids: tuple[str, ...]


class OfferGenerator:
    """Samples uniformly over valid ``(team, decade)`` pairs (Sec.3.2)."""

    def __init__(self, valid_pairs: dict[Pair, tuple[PlayerRecord, ...]], rng: random.Random):
        self.valid_pairs = valid_pairs
        self.keys: list[Pair] = list(valid_pairs.keys())
        self.rng = rng

    def draw(
        self,
        *,
        exclude_team: Optional[str] = None,
        exclude_decade: Optional[str] = None,
        lock_team: Optional[str] = None,
        lock_decade: Optional[str] = None,
    ) -> Optional[Pair]:
        """Uniformly pick a valid pair under lock/exclude filters; None if empty."""
        candidates: list[Pair] = []
        for team, decade in self.keys:
            if lock_team is not None and team != lock_team:
                continue
            if lock_decade is not None and decade != lock_decade:
                continue
            if exclude_team is not None and team == exclude_team:
                continue
            if exclude_decade is not None and decade == exclude_decade:
                continue
            candidates.append((team, decade))
        if not candidates:
            return None
        return self.rng.choice(candidates)


def _offer_records(
    pair_players: Sequence[PlayerRecord], roster: Sequence[PlayerRecord]
) -> list[PlayerRecord]:
    """Players in a pair, minus those already on the roster (Sec.3.3)."""
    taken = {p.id for p in roster}
    return [p for p in pair_players if p.id not in taken]


def _draw_offerable(
    gen: OfferGenerator, roster: Sequence[PlayerRecord]
) -> tuple[Pair, list[PlayerRecord]]:
    """Draw a fresh pair that still has at least one un-taken player to offer."""
    for _ in range(_MAX_DRAW_ATTEMPTS):
        pair = gen.draw()
        assert pair is not None  # the full valid set is never empty
        records = _offer_records(gen.valid_pairs[pair], roster)
        if records:
            return pair, records
    raise RuntimeError("Could not draw a pair with un-taken players (degenerate data).")


def _has_team_alt(valid_pairs: dict[Pair, tuple], team: str, decade: str) -> bool:
    """Is there another team valid in this decade (a team-skip would do something)?"""
    return any(t != team for (t, d) in valid_pairs if d == decade)


def _has_decade_alt(valid_pairs: dict[Pair, tuple], team: str, decade: str) -> bool:
    """Is there another decade valid for this team (a decade-skip would act)?"""
    return any(d != decade for (t, d) in valid_pairs if t == team)


def play_game(
    policy_module,
    valid_pairs: dict[Pair, tuple[PlayerRecord, ...]],
    rng: random.Random,
    knobs: Optional[Knobs] = None,
) -> GameResult:
    """Play one full game with ``policy_module.choose_action`` and score it."""
    if knobs is None:
        knobs = getattr(policy_module, "KNOBS", None) or Knobs()
    assert_scalar_knobs(knobs)

    gen = OfferGenerator(valid_pairs, rng)
    # The static wheel universe (labels a player can see), computed once per game.
    all_teams = tuple(sorted({t for (t, _d) in valid_pairs}))
    all_decades = tuple(sorted({d for (_t, d) in valid_pairs}))
    roster: list[PlayerRecord] = []
    cache: dict = {}  # per-game; wiped here so nothing leaks across games
    team_skips_left = 1
    decade_skips_left = 1
    dnf = False

    for round_index in range(ROUNDS):
        (team, decade), records = _draw_offerable(gen, roster)

        while True:
            offer = tuple(to_offered(p) for p in records)
            id_to_record = {p.id: p for p in records}
            team_skip_possible = (
                team_skips_left > 0 and _has_team_alt(valid_pairs, team, decade)
            )
            decade_skip_possible = (
                decade_skips_left > 0 and _has_decade_alt(valid_pairs, team, decade)
            )

            view = PolicyView(
                offer=offer,
                offer_team=team,
                offer_decade=decade,
                all_teams=all_teams,
                all_decades=all_decades,
                roster=tuple(to_offered(p) for p in roster),
                round_index=round_index,
                team_skips_left=team_skips_left,
                decade_skips_left=decade_skips_left,
                team_skip_possible=team_skip_possible,
                decade_skip_possible=decade_skip_possible,
                knobs=knobs,
                cache=cache,
            )

            action = policy_module.choose_action(view)

            if action.kind == "skip_team":
                if not team_skip_possible:
                    raise ValueError("Policy requested an impossible team-skip.")
                result = gen.draw(lock_decade=decade, exclude_team=team)
                assert result is not None  # guaranteed by team_skip_possible
                team_skips_left -= 1
                team, decade = result
                records = _offer_records(valid_pairs[(team, decade)], roster)
                if not records:  # extremely rare; redraw a fresh offerable pair
                    (team, decade), records = _draw_offerable(gen, roster)
                continue

            if action.kind == "skip_decade":
                if not decade_skip_possible:
                    raise ValueError("Policy requested an impossible decade-skip.")
                result = gen.draw(lock_team=team, exclude_decade=decade)
                assert result is not None
                decade_skips_left -= 1
                team, decade = result
                records = _offer_records(valid_pairs[(team, decade)], roster)
                if not records:
                    (team, decade), records = _draw_offerable(gen, roster)
                continue

            # --- a pick ---
            if action.kind != "pick" or action.player_id is None:
                raise ValueError(f"Unexpected action: {action!r}")
            chosen = id_to_record.get(action.player_id)
            if chosen is None:
                raise ValueError(
                    f"Policy picked {action.player_id!r}, not in the current offer."
                )

            # Honesty / legality check: the pick must keep a full lineup
            # possible -- UNLESS no offered player is feasible (a genuine forced
            # dead-end, which we record and verify ~never happens).
            feasible_exists = any(
                can_complete_lineup(roster, id_to_record[pid]) for pid in id_to_record
            )
            if feasible_exists and not can_complete_lineup(roster, chosen):
                raise ValueError(
                    "Policy picked an infeasible player while a feasible one existed."
                )

            roster.append(chosen)
            break

    if not is_valid_final(roster):
        dnf = True

    ovr = team_ovr(roster)
    wins = wins_from_ovr(ovr)
    return GameResult(
        wins=wins,
        ovr=ovr,
        perfect=(wins >= 82),
        dnf=dnf,
        roster_ids=tuple(p.id for p in roster),
    )
