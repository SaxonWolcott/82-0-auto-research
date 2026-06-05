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
  the only feedback that exists: how many games you win.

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
    w_rpg=1.5,
    w_apg=2.0,
    w_spg=2.5,
    w_bpg=2.5,
    respin_margin=5.0,
    hoard_until_round=1,  # > 5 => never skip (yet)
)


# --- Module-level tunable constants (scalars only; discovered by the loop). ---
# Absolute quality bar for a re-spin: if the best feasible player in this offer
# scores below this (under our stat weights), and we still have a skip, re-spin.
# Discovered from win outcomes, not from any scoring formula.
RESPIN_THRESHOLD = 48.0
# Don't bother re-spinning in the final round by default (no rounds left to make
# the gamble pay off relative to its variance). Set high to skip in all rounds.
LAST_SKIP_ROUND = 5
# Small bonus per eligible position a player has, used only to break ties /
# nudge selection toward roster flexibility (does not affect the skip bar).
FLEX_BONUS = 2.0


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
    # Selection key nudges toward position flexibility; the skip bar still uses
    # the pure stat value so its calibration is unaffected.
    best = max(pool, key=lambda p: _pick_value(p, k) + FLEX_BONUS * len(p.positions))
    best_value = _pick_value(best, k)

    # Remember how good the best player has looked in every offer we've seen this
    # game, to estimate what a fresh spin tends to offer (within-game memory).
    seen = view.cache.setdefault("seen_best_values", [])
    seen.append(best_value)
    running_avg = sum(seen) / len(seen)

    round_no = view.round_index + 1  # 1..5
    can_skip = view.team_skip_possible or view.decade_skip_possible

    # Re-spin when this offer's best feasible player is below an absolute quality
    # bar and we still have a skip to spend (and we're not past the last round we
    # bother skipping in). The bar is a tuned scalar discovered from win outcomes.
    if (
        round_no <= LAST_SKIP_ROUND
        and can_skip
        and best_value < RESPIN_THRESHOLD
    ):
        if view.team_skip_possible:
            return Action(kind="skip_team")
        return Action(kind="skip_decade")

    return Action(kind="pick", player_id=best.id)
