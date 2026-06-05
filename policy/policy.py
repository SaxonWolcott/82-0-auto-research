"""THE POLICY -- the single file the auto-research agent edits (== train.py).

Rules of engagement (see program.md):

* Implement exactly ``choose_action(view) -> Action``.
* You may ONLY read from ``view`` (revealed game state) and ``view.knobs``
  (tuned scalars). You may write to ``view.cache`` to remember things you have
  seen THIS game (it is wiped between games).
* You do NOT know the scoring system. Do not import ``harness.scoring`` /
  ``harness.data`` / ``harness.engine``, do not read ``players.json``, and do
  not hardcode any scoring weights. Judge players from the visible box-score
  stats with your own tunable weights, and let the loop find good values from
  the only feedback that exists: the rating your lineups earn.

ROSTER-AWARE campaign result: pick value-first; re-spin on an absolute quality
bar that is RAISED in the final two rounds (state/round-aware). Tested but
DISCARDED: need-bonus for open slots, per-position scarcity premiums, open-slot
tiebreaks, roster-strength-adaptive bar, position-constraint-cost skipping --
all regressed or were neutral. Value-first picking already keeps the lineup
feasible; the genuine lever is being a pickier gambler in the high-leverage
last rounds, where a re-spin replaces a weak final piece.
"""

from __future__ import annotations

from harness.view import Action, Knobs, PolicyView

# Tunable scalars (scalars only -- no lookup tables).
KNOBS = Knobs(
    w_ppg=1.0,
    w_rpg=1.0,
    w_apg=2.0,
    w_spg=4.0,
    w_bpg=4.0,
    respin_margin=48.0,  # base quality bar; skip offers below this
    hoard_until_round=5,  # re-spin in rounds 1..5
)

# Round-conditioned extra pickiness (state-aware): how much to RAISE the skip bar
# in rounds 4 and 5. The last picks are the highest-leverage -- a re-spin there
# replaces a weak final piece, which is what flips a near-miss into 82-0. Being
# pickier earlier instead (burning skips up front) craters P(82-0).
BAR_R4 = 6.0  # extra bar in round 4 (round_index == 3)
BAR_R5 = 4.0  # extra bar in round 5 (round_index == 4)
FLEX_TOL = 3.0  # near-equal players within this value tolerance are tie-broken on flexibility


def _pick_value(player, k: Knobs) -> float:
    """How good this player looks, from visible stats under the policy's weights."""
    return (
        k.w_ppg * player.ppg
        + k.w_rpg * player.rpg
        + k.w_apg * player.apg
        + k.w_spg * player.spg
        + k.w_bpg * player.bpg
    )


def choose_action(view: PolicyView) -> Action:
    k = view.knobs

    # Among the offered players, keep only those that still let us fill all five
    # positions (the visible placement rule), then take the best-looking one.
    feasible = [p for p in view.offer if view.is_feasible(p)]
    pool = feasible or list(view.offer)  # forced pick if nothing stays feasible

    best = max(pool, key=lambda p: _pick_value(p, k))
    best_value = _pick_value(best, k)

    # Tie-break near-equal players toward more position flexibility, to avoid
    # painting ourselves into a forced weak pick later.
    flex_pool = [p for p in pool if _pick_value(p, k) >= best_value - FLEX_TOL]
    best = max(flex_pool, key=lambda p: (len(p.positions), _pick_value(p, k)))

    # Track best values seen this game (within-game memory).
    seen = view.cache.setdefault("seen_best_values", [])
    seen.append(best_value)

    round_no = view.round_index + 1  # 1..5
    can_skip = view.team_skip_possible or view.decade_skip_possible

    # State/round-aware skip bar: raise the quality bar in the last two rounds, so
    # we re-spin a weak late offer (the highest-leverage place to fix a piece).
    bar = k.respin_margin
    if round_no == 4:
        bar += BAR_R4
    elif round_no == 5:
        bar += BAR_R5

    if (
        round_no <= k.hoard_until_round
        and can_skip
        and best_value < bar
    ):
        if view.team_skip_possible:
            return Action(kind="skip_team")
        return Action(kind="skip_decade")

    return Action(kind="pick", player_id=best.id)
