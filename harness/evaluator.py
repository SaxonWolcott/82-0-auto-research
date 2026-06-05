"""Evaluate a policy over a FIXED, SEEDED set of games (the budget). FIXED.

This is the analog of Karpathy's ``val_bpb`` under a fixed time budget: every
experiment runs the *same* ``(seed, n_games)`` set, so a change in the metric is
pure policy signal and experiments are directly comparable. Per-game RNG is
derived deterministically from the master seed, so results are reproducible and
independent of how the games are scheduled.

The headline metric is **P(82-0)** -- the fraction of games that reach a perfect
season; higher is better. It is a rare-event metric (only a few percent of
games), so it is noisier than the mean-based metrics and benefits from a larger
``n_games``. Mean OVR and mean wins are reported as secondary context.
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

from .engine import play_game

# The comparability budget. Treat as constant across the whole research run --
# changing it invalidates comparisons with prior experiments and the targets.
DEFAULT_SEED = 82
DEFAULT_GAMES = 20_000


def game_rng(seed: int, index: int) -> random.Random:
    """Deterministic, well-separated per-game RNG stream."""
    return random.Random(f"{seed}:{index}")


@dataclass(frozen=True)
class EvalResult:
    n_games: int
    seed: int
    mean_wins: float
    p_perfect: float  # P(82-0)
    p_ge_80: float
    mean_ovr: float
    dnf_rate: float
    wins_histogram: dict[int, int]

    def summary(self) -> str:
        # P(82-0) is the headline optimization metric; ovr/wins are context.
        return (
            f"P(82-0)={self.p_perfect * 100:.3f}%  "
            f"mean_ovr={self.mean_ovr:.3f}  "
            f"mean_wins={self.mean_wins:.3f}  "
            f"P(>=80)={self.p_ge_80 * 100:.2f}%  "
            f"dnf={self.dnf_rate * 100:.3f}%  "
            f"(seed={self.seed}, games={self.n_games})"
        )


def evaluate(policy_module, valid_pairs, *, seed=DEFAULT_SEED, n_games=DEFAULT_GAMES) -> EvalResult:
    """Run ``policy_module`` over ``n_games`` seeded games and aggregate metrics."""
    total_wins = 0
    total_ovr = 0.0
    perfect = 0
    ge80 = 0
    dnf = 0
    hist: Counter = Counter()

    knobs = getattr(policy_module, "KNOBS", None)

    for i in range(n_games):
        result = play_game(policy_module, valid_pairs, game_rng(seed, i), knobs)
        total_wins += result.wins
        total_ovr += result.ovr
        hist[result.wins] += 1
        if result.perfect:
            perfect += 1
        if result.wins >= 80:
            ge80 += 1
        if result.dnf:
            dnf += 1

    return EvalResult(
        n_games=n_games,
        seed=seed,
        mean_wins=total_wins / n_games,
        p_perfect=perfect / n_games,
        p_ge_80=ge80 / n_games,
        mean_ovr=total_ovr / n_games,
        dnf_rate=dnf / n_games,
        wins_histogram=dict(sorted(hist.items())),
    )
