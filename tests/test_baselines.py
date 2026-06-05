"""Faithfulness gate: reproduce the published numbers from reference Sec.8.A.

These run ONLY when the real players.json is present in the project root. They
are the acceptance bar -- if greedy and champion don't land near their published
values, the simulator is unfaithful and must be fixed before trusting any
optimization. Ranges are loosened to absorb the smaller (faster) game count used
here; tighten / raise --games for a definitive check.
"""

import os

import pytest

import baselines.champion as champion
import baselines.greedy as greedy
from harness.data import build_valid_pairs, load_players
from harness.evaluator import evaluate

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PLAYERS = os.path.join(_ROOT, "players.json")

pytestmark = pytest.mark.skipif(
    not os.path.exists(_PLAYERS),
    reason="players.json not present; drop the real data in the project root to run.",
)

_GAMES = 4000  # SE ~ 0.15 wins; enough to distinguish the ~4-win effects


@pytest.fixture(scope="module")
def valid_pairs():
    return build_valid_pairs(load_players(_PLAYERS))


def test_player_count_sane(valid_pairs):
    total = sum(len(v) for v in valid_pairs.values())
    # reference: ~10,621 players after filters across ~180 valid pairs.
    assert 9000 <= total <= 11000
    assert 150 <= len(valid_pairs) <= 200


def test_82_0_is_reachable(valid_pairs):
    # Confirm an OVR >= 110 lineup exists (Sec.8.A #1: unconstrained best ~139.4).
    from harness.scoring import team_ovr

    everyone = [p for players in valid_pairs.values() for p in players]
    # cheap heuristic lineup: top scorers covering all 5 slots
    top = sorted(everyone, key=lambda p: p.ppg + p.rpg + p.apg, reverse=True)
    chosen, used = [], set()
    for p in top:
        slot = next((s for s in p.positions if s not in used), None)
        if slot:
            used.add(slot)
            chosen.append(p)
        if len(chosen) == 5:
            break
    assert team_ovr(chosen) >= 110.0


def test_greedy_baseline_matches_published(valid_pairs):
    res = evaluate(greedy, valid_pairs, seed=82, n_games=_GAMES)
    # Published: ~66.1 mean wins.
    assert 64.5 <= res.mean_wins <= 67.5, res.summary()
    assert res.dnf_rate == 0.0


def test_champion_beats_greedy_and_matches_published(valid_pairs):
    champion.configure(valid_pairs)
    champ = evaluate(champion, valid_pairs, seed=82, n_games=_GAMES)
    base = evaluate(greedy, valid_pairs, seed=82, n_games=_GAMES)
    # Published: champion ~70.0 mean wins, clearly above greedy ~66.1.
    assert champ.mean_wins > base.mean_wins
    assert 68.0 <= champ.mean_wins <= 72.0, champ.summary()
