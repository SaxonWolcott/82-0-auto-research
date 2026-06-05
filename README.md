# 82-0 Auto-Research

A from-scratch recreation of Andrej Karpathy's [`autoresearch`](https://github.com/karpathy/autoresearch)
loop, applied to optimizing a policy that plays the [82-0.com](https://www.82-0.com/)
basketball drafting game (Classic mode). A learning project.

## The idea (Karpathy's loop, mapped to 82-0)

| Karpathy | here |
|---|---|
| `prepare.py` — fixed harness | `harness/` — game simulator + §4 scorer + evaluator (**never edited**) |
| `train.py` — the one file the agent edits | `policy/policy.py` — the draft policy |
| `program.md` — human-edited instructions | `program.md` |
| `val_bpb` under a fixed 5-min budget | **mean wins** over a fixed seeded set of games (`seed=82, games=20000`) |
| log of experiments | `results/EXPERIMENTS.md` |

The agent edits `policy/policy.py`, runs the evaluator, keeps the change if mean
wins improved (else reverts), logs it, and repeats.

## The no-cheat boundary

The policy plays **per-game** with no omniscience. It is only ever handed a
`PolicyView` of revealed state (the current offer with stats, the roster, the
round, the skip budget) plus a per-game `cache` (wiped between games). The full
`players.json` lives only in the harness and never crosses to the policy. The
only cross-game knowledge allowed is scalar `Knobs` — **no data-derived lookup
tables**. `tests/test_policy_honesty.py` enforces this structurally.

(The `baselines/` are *oracle* references allowed to use the full data, solely to
confirm the simulator reproduces published numbers — they are not the optimized
policy.)

## Setup

1. **Provide the data.** Export `players.json` from the live site and drop it in
   this folder (DevTools → Application → localStorage `nba_players_local_cache`,
   or the Network request to `players_flat.json`). The loader accepts a flat
   array or a `{...,"data":[...]}` cache wrapper.
2. (optional) `pip install pytest`

## Use

```
python -m pytest tests -q                    # run the suite (faithfulness gate runs once data is present)
python -m harness.runner --baseline greedy   # reference: ~66.1 mean wins
python -m harness.runner --baseline champion # reference: ~70.0 mean wins
python -m harness.runner --log               # evaluate policy/policy.py, append to results/EXPERIMENTS.md
```

Then drive the loop: edit `policy/policy.py` → re-run → keep/discard → log
(`program.md` has the full protocol and the known levers).

## Layout

```
harness/   scoring.py data.py matching.py engine.py view.py evaluator.py runner.py   [FIXED]
policy/    policy.py            # the ONE file the optimizing agent edits            [AGENT]
baselines/ greedy.py champion.py # oracle references for validating the simulator    [FIXED]
tests/     scoring/matching/engine/data/honesty/baselines                            [FIXED]
program.md  results/EXPERIMENTS.md  players.json
```

Status: simulator + evaluator + loop scaffolding complete and unit-tested
against synthetic data; the published-number faithfulness gate
(`tests/test_baselines.py`) activates as soon as the real `players.json` is in
place.
