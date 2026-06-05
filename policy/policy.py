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

This is the STARTING policy: deliberately simple and uninformed. It picks the
player whose visible stats look best under equal weights, and never re-spins.
Improving it -- learning which stats matter and when a re-spin is worth a skip --
is the job of the auto-research loop.
"""

from __future__ import annotations

from harness.view import Action, Knobs, PolicyView

# Tunable scalars. They start uninformed (all stat weights equal; skipping off).
KNOBS = Knobs(
    w_ppg=1.0,
    w_rpg=1.0,
    w_apg=2.0,
    w_spg=4.0,
    w_bpg=4.0,
    respin_margin=48.0,  # absolute quality bar; skip offers below this
    hoard_until_round=5,  # re-spin in rounds 1..5
)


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
    tol = 3.0
    flex_pool = [p for p in pool if _pick_value(p, k) >= best_value - tol]
    best = max(flex_pool, key=lambda p: (len(p.positions), _pick_value(p, k)))

    # Track best values seen this game (within-game memory).
    seen = view.cache.setdefault("seen_best_values", [])
    seen.append(best_value)

    round_no = view.round_index + 1  # 1..5
    can_skip = view.team_skip_possible or view.decade_skip_possible

    # Ceiling-chasing re-spin: if the best player on offer is below an absolute
    # quality bar (respin_margin), and we still have a skip and haven't passed
    # the hoard round, re-spin to chase a stronger offer.
    if (
        round_no <= k.hoard_until_round
        and can_skip
        and best_value < k.respin_margin
    ):
        if view.team_skip_possible:
            return Action(kind="skip_team")
        return Action(kind="skip_decade")

    return Action(kind="pick", player_id=best.id)
