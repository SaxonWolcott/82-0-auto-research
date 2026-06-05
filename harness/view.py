"""The policy/harness boundary (the structural no-cheat wall). FIXED.

The optimizing agent's policy (``policy/policy.py``) is *only* ever handed a
:class:`PolicyView`. That view deliberately contains **only revealed game
state**:

* the current offer (the players in the drawn ``(team, decade)``), with stats --
  this is Classic mode, where stats are visible;
* the roster picked so far this game;
* the round index and remaining skip budget;
* a per-game ``cache`` dict the policy may write to (wiped between games);
* the tuned scalar :class:`Knobs`.

It deliberately does **not** contain: ``players.json``, the valid-pairs index,
any other team-decade's roster, future offers, or the RNG/seed. The only
cross-game knowledge a policy may carry is the scalar knobs -- no data-derived
lookup tables.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Optional

from .matching import can_complete_lineup


@dataclass(frozen=True)
class OfferedPlayer:
    """A sanitized, immutable copy of a player as shown in the draft offer."""

    id: str
    player: str
    team: str
    era: str
    pos: str
    ppg: float
    rpg: float
    apg: float
    spg: float
    bpg: float
    positions: tuple[str, ...]


@dataclass(frozen=True)
class Knobs:
    """Tuned cross-game scalars -- the ONLY knowledge allowed to persist.

    These are the policy's *beliefs/levers*, not the game's formula. They start
    deliberately uninformed (all stat weights equal, skipping disabled); the
    auto-research loop must DISCOVER good values from win outcomes alone.

    Invariant (enforced by :func:`assert_scalar_knobs` and a test): every field
    must be a scalar (number / bool). No lists, dicts, or arrays -- those would
    be data-derived lookup tables, which the no-cheat rule forbids.
    """

    # The policy's guess at how much each visible stat is worth, per unit. Start
    # all equal (uninformed). The true game weights are NOT known to the policy.
    w_ppg: float = 1.0
    w_rpg: float = 1.0
    w_apg: float = 1.0
    w_spg: float = 1.0
    w_bpg: float = 1.0
    # Re-spin levers. hoard_until_round > 5 means "never skip" -- the starting
    # policy does not re-spin at all until the loop discovers it helps.
    respin_margin: float = 0.0
    hoard_until_round: int = 6


def assert_scalar_knobs(knobs: Knobs) -> None:
    """Raise if any knob is non-scalar (the scalars-only honesty invariant)."""
    for f in fields(knobs):
        v = getattr(knobs, f.name)
        if not isinstance(v, (int, float, bool)):
            raise TypeError(
                f"Knob {f.name!r} must be a scalar (no lookup tables allowed); "
                f"got {type(v).__name__}."
            )


@dataclass(frozen=True)
class Action:
    """A policy decision: pick a specific player, or request one of the skips."""

    kind: str  # "pick" | "skip_team" | "skip_decade"
    player_id: Optional[str] = None  # required iff kind == "pick"


@dataclass(frozen=True)
class PolicyView:
    """Everything (and only what) the policy is allowed to see for one decision."""

    offer: tuple[OfferedPlayer, ...]
    offer_team: str
    offer_decade: str
    # The static universe a player can read off the wheel: every team and every
    # decade that exists in the game. This is NOT the player list -- it does not
    # say which (team, decade) combos are populated or who plays for them.
    all_teams: tuple[str, ...]
    all_decades: tuple[str, ...]
    roster: tuple[OfferedPlayer, ...]
    round_index: int  # 0..4
    team_skips_left: int  # 0 or 1 (game-level budget)
    decade_skips_left: int  # 0 or 1
    # Whether a skip would actually do something right now (budget>0 AND a
    # redraw target exists). Mirrors that the real site lets you click skip but
    # silently no-ops when nothing else qualifies; we surface it as a boolean so
    # the policy never deadlocks. It leaks only "an alternative exists", never
    # any stats/rosters.
    team_skip_possible: bool
    decade_skip_possible: bool
    knobs: Knobs
    cache: dict  # per-game scratch; reset at game start

    # The ONLY helper exposed to the policy. Feasibility is the position rule a
    # player can see on screen (you may only drop a player into an empty,
    # eligible slot, and you must end with all five distinct slots filled). It is
    # NOT the scoring system -- the policy is never given the OVR/wins formula,
    # because a real Classic-mode player does not know it.
    def is_feasible(self, candidate: OfferedPlayer) -> bool:
        return can_complete_lineup(self.roster, candidate)


def to_offered(p) -> OfferedPlayer:
    """Project a :class:`harness.data.PlayerRecord` into an :class:`OfferedPlayer`."""
    return OfferedPlayer(
        id=p.id,
        player=p.player,
        team=p.team,
        era=p.era,
        pos=p.pos,
        ppg=p.ppg,
        rpg=p.rpg,
        apg=p.apg,
        spg=p.spg,
        bpg=p.bpg,
        positions=tuple(p.positions),
    )
