"""Greedy baseline: pick the feasible player that maximizes team OVR; never skip.

Faithfulness target (reference Sec.8.A #2): ~66.1 mean wins, P(82-0) ~0.77%.
This is the firmest end-to-end check -- it exercises the offer generator, the
scorer (including the spg/bpg coupling, since it ranks by true marginal OVR),
and the feasibility matching together, using only revealed info.
"""

from __future__ import annotations

from harness.scoring import team_ovr  # oracle: baselines may use the real formula
from harness.view import Action, PolicyView


def choose_action(view: PolicyView) -> Action:
    feasible = [p for p in view.offer if view.is_feasible(p)]
    pool = feasible or list(view.offer)
    # Rank by the true marginal team OVR of adding each candidate.
    best = max(pool, key=lambda p: team_ovr(list(view.roster) + [p]))
    return Action(kind="pick", player_id=best.id)
