"""Champion baseline (oracle): naive additive pick + hoarded, EV-driven re-spin.

Faithfulness target (reference Sec.8.A #24/#25): ~70.0 mean wins, P(82-0) ~2.7%.

This is an *oracle* reference: it uses the full dataset (via :func:`configure`)
to compute the re-spin expected values the way the reference's champion did --
"avg over the other valid teams in this decade" / "other valid decades for this
team". That uses unrevealed rosters, which the strict ``policy/policy.py`` is NOT
allowed to do; here it is fine because the baseline exists only to confirm the
simulator reproduces the published numbers.
"""

from __future__ import annotations

from harness.view import Action, Knobs, PolicyView

KNOBS = Knobs(respin_margin=0.6, hoard_until_round=3)

# Filled by configure(); maps (team, decade) -> best naive pick value, plus
# adjacency lists for skip enumeration.
_BEST_VAL: dict[tuple[str, str], float] = {}
_TEAMS_BY_DECADE: dict[str, list[str]] = {}
_DECADES_BY_TEAM: dict[str, list[str]] = {}


def _naive(p) -> float:
    return p.ppg + p.rpg + p.apg


def configure(valid_pairs) -> None:
    """Precompute the team-decade quality map from the full dataset (oracle)."""
    _BEST_VAL.clear()
    _TEAMS_BY_DECADE.clear()
    _DECADES_BY_TEAM.clear()
    for (team, decade), players in valid_pairs.items():
        _BEST_VAL[(team, decade)] = max(_naive(p) for p in players)
        _TEAMS_BY_DECADE.setdefault(decade, []).append(team)
        _DECADES_BY_TEAM.setdefault(team, []).append(decade)


def _team_skip_ev(team: str, decade: str):
    vals = [_BEST_VAL[(t, decade)] for t in _TEAMS_BY_DECADE.get(decade, []) if t != team]
    return sum(vals) / len(vals) if vals else None


def _decade_skip_ev(team: str, decade: str):
    vals = [_BEST_VAL[(team, d)] for d in _DECADES_BY_TEAM.get(team, []) if d != decade]
    return sum(vals) / len(vals) if vals else None


def choose_action(view: PolicyView) -> Action:
    feasible = [p for p in view.offer if view.is_feasible(p)]
    pool = feasible or list(view.offer)
    best = max(pool, key=_naive)
    best_value = _naive(best)

    round_no = view.round_index + 1
    if round_no >= view.knobs.hoard_until_round:
        margin = view.knobs.respin_margin
        best_skip = None
        best_ev = best_value + margin  # must beat current pick by the margin
        if view.team_skip_possible:
            ev = _team_skip_ev(view.offer_team, view.offer_decade)
            if ev is not None and ev > best_ev:
                best_ev, best_skip = ev, "skip_team"
        if view.decade_skip_possible:
            ev = _decade_skip_ev(view.offer_team, view.offer_decade)
            if ev is not None and ev > best_ev:
                best_ev, best_skip = ev, "skip_decade"
        if best_skip is not None:
            return Action(kind=best_skip)

    return Action(kind="pick", player_id=best.id)
