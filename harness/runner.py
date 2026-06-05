"""CLI to run one experiment: load data, evaluate a policy, print + log. FIXED.

The "run one experiment" primitive (analog of ``uv run train.py``):

    python -m harness.runner                       # evaluate policy/policy.py
    python -m harness.runner --baseline greedy     # evaluate a reference baseline
    python -m harness.runner --games 5000 --log    # quick run, append to log

It imports the *current* policy module fresh, so the optimizing agent just edits
``policy/policy.py`` and re-runs this.
"""

from __future__ import annotations

import argparse
import importlib
import os
from datetime import datetime, timezone

from .data import build_valid_pairs, load_players
from .evaluator import DEFAULT_GAMES, DEFAULT_SEED, EvalResult, evaluate

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_PLAYERS = os.path.join(_PROJECT_ROOT, "players.json")
_EXPERIMENTS_LOG = os.path.join(_PROJECT_ROOT, "results", "EXPERIMENTS.md")

_POLICY_MODULES = {
    "policy": "policy.policy",
    "greedy": "baselines.greedy",
    "champion": "baselines.champion",
}


def _resolve_module_name(arg: str) -> str:
    return _POLICY_MODULES.get(arg, arg)


def _append_log(name: str, result: EvalResult) -> None:
    os.makedirs(os.path.dirname(_EXPERIMENTS_LOG), exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    line = (
        f"- {stamp} | `{name}` | {result.summary()}\n"
    )
    with open(_EXPERIMENTS_LOG, "a", encoding="utf-8") as fh:
        fh.write(line)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run one 82-0 policy experiment.")
    parser.add_argument("--policy", default="policy", help="module: policy|greedy|champion|<dotted>")
    parser.add_argument("--baseline", default=None, help="shortcut for --policy <name>")
    parser.add_argument("--players", default=_DEFAULT_PLAYERS, help="path to players.json")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--games", type=int, default=DEFAULT_GAMES)
    parser.add_argument("--log", action="store_true", help="append result to results/EXPERIMENTS.md")
    args = parser.parse_args(argv)

    if not os.path.exists(args.players):
        parser.error(
            f"players.json not found at {args.players}.\n"
            "Export it from the live site (DevTools > Application > localStorage "
            "key 'nba_players_local_cache', or the Network request to "
            "players_flat.json) and drop it in the project root, or pass --players."
        )

    target = args.baseline or args.policy
    module_name = _resolve_module_name(target)

    players = load_players(args.players)
    valid_pairs = build_valid_pairs(players)
    print(
        f"Loaded {len(players)} players across {len(valid_pairs)} valid (team, decade) pairs."
    )

    policy_module = importlib.import_module(module_name)
    # Oracle baselines may need the full dataset (the strict policy never does).
    if hasattr(policy_module, "configure"):
        policy_module.configure(valid_pairs)
    result = evaluate(policy_module, valid_pairs, seed=args.seed, n_games=args.games)

    print(f"[{target}] {result.summary()}")
    if args.log:
        _append_log(target, result)
        print(f"Logged to {_EXPERIMENTS_LOG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
