"""Engine plumbing tests against synthetic data: determinism, legality, skips."""

import random

from conftest import make_synthetic_pairs

import baselines.champion as champion
import baselines.greedy as greedy
import policy.policy as policy
from harness.engine import play_game
from harness.evaluator import evaluate, game_rng


def test_rng_determinism_same_seed():
    pairs = make_synthetic_pairs()
    a = evaluate(greedy, pairs, seed=7, n_games=200)
    b = evaluate(greedy, pairs, seed=7, n_games=200)
    assert a.mean_wins == b.mean_wins
    assert a.wins_histogram == b.wins_histogram
    assert a.mean_ovr == b.mean_ovr


def test_single_game_is_well_formed():
    pairs = make_synthetic_pairs()
    res = play_game(greedy, pairs, game_rng(1, 0))
    assert 0 <= res.wins <= 82
    assert res.ovr > 0
    assert len(res.roster_ids) == 5
    assert len(set(res.roster_ids)) == 5  # no duplicate players


def test_no_dnf_over_many_games():
    pairs = make_synthetic_pairs()
    res = evaluate(greedy, pairs, seed=3, n_games=500)
    assert res.dnf_rate == 0.0


def test_policy_runs_and_respects_skip_budget():
    # The strict policy may request skips; the engine asserts legality internally,
    # so a clean run over many games means no illegal skip/pick was attempted.
    pairs = make_synthetic_pairs()
    res = evaluate(policy, pairs, seed=11, n_games=500)
    assert 0 <= res.mean_wins <= 82
    assert res.dnf_rate == 0.0


def test_champion_oracle_runs():
    pairs = make_synthetic_pairs()
    champion.configure(pairs)
    res = evaluate(champion, pairs, seed=5, n_games=300)
    assert 0 <= res.mean_wins <= 82
    assert res.dnf_rate == 0.0
