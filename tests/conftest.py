"""Make the project root importable and provide synthetic-data helpers for tests."""

from __future__ import annotations

import os
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from harness.data import PlayerRecord  # noqa: E402


def mk(pid, ppg, rpg, apg, spg=0.0, bpg=0.0, positions=("PG", "SG", "SF", "PF", "C"),
       team="T", era="2000s", player=None):
    """Build a PlayerRecord with sensible defaults for tests."""
    return PlayerRecord(
        id=str(pid),
        player=player or str(pid),
        team=team,
        era=era,
        pos=positions[0],
        ppg=ppg,
        rpg=rpg,
        apg=apg,
        spg=spg,
        bpg=bpg,
        positions=tuple(positions),
    )


def make_synthetic_pairs():
    """A small but complete (team, decade) index sufficient to play full games.

    Every player is eligible at all 5 slots, so feasibility always holds -- this
    isolates the engine/offer/skip plumbing from the matching logic (tested
    separately). Stats vary by team+decade so re-spins have signal.
    """
    teams = [f"T{i}" for i in range(6)]
    decades = ["1990s", "2000s", "2010s", "2020s"]
    pairs: dict[tuple[str, str], tuple] = {}
    for ti, team in enumerate(teams):
        for di, decade in enumerate(decades):
            players = []
            for k in range(5):
                base = 10 + ti * 2 + di + k  # deterministic spread
                players.append(
                    mk(
                        pid=f"{team}-{decade}-{k}",
                        ppg=float(base),
                        rpg=float(base * 0.5),
                        apg=float(base * 0.3),
                        spg=float(k % 3) * 0.5,  # some zeros to exercise coupling
                        bpg=float((k + 1) % 2) * 0.4,
                        team=team,
                        era=decade,
                    )
                )
            pairs[(team, decade)] = tuple(players)
    return pairs


@pytest.fixture
def synthetic_pairs():
    return make_synthetic_pairs()
