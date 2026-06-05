# 82-0 Auto-Research

A from-scratch recreation of Andrej Karpathy's [`autoresearch`](https://github.com/karpathy/autoresearch)
loop, applied to optimizing a policy that plays the [82-0.com](https://www.82-0.com/)
basketball drafting game (Classic mode). A learning project — the goal is to
demonstrate the auto-research loop end to end: a fixed harness, a single
agent-edited policy, a comparable metric, and AI agents that improve the policy
overnight while logging their experiments.

## The game in one paragraph

You build a 5-man lineup over 5 rounds. Each round a wheel lands on a random
`(team, decade)` and you must pick one of that group's players and slot them at
PG/SG/SF/PF/C. You get one team-skip and one decade-skip per game to re-spin a
bad offer. After 5 picks, your players' box-score stats become a **Team OVR** →
a win total out of 82 (82-0 = perfect). The binding constraint isn't talent —
it's the random offers.

## The idea (Karpathy's loop, mapped to 82-0)

| Karpathy `autoresearch` | here |
|---|---|
| `prepare.py` — fixed harness | `harness/` — game simulator + scorer + evaluator (**never edited**) |
| `train.py` — the one file the agent edits | `policy/policy.py` — the draft policy |
| `program.md` — human-edited instructions | `program.md` |
| `val_bpb` under a fixed 5-min budget | a chosen metric over a **fixed seeded set of games** (`seed=82, games=20000`) |
| log of experiments | `results/EXPERIMENTS.md` |

The loop: an agent reads `program.md` + the log, forms one hypothesis, edits
**only** `policy/policy.py`, runs the evaluator, **keeps** the change if the
metric improved (else reverts), appends to the log, and repeats. The metric is
swappable in `harness/evaluator.py` — this project ran it for mean wins, mean
OVR, and P(82-0).

## The no-cheat boundary (the load-bearing design)

The policy plays **per-game with no omniscience**, like a real Classic-mode
player. It is only ever handed a `PolicyView` of *revealed* state — the current
offer with stats, the roster, the round, the skip budget, the set of teams/
decades on the wheel — plus a per-game `cache` that is wiped between games.

It is structurally prevented from:
- seeing the full `players.json`, other team-decades, or future offers;
- **knowing the scoring formula** — a real player sees stats, not the grading
  function. The policy ranks players with its own tunable weights and must
  *discover* what matters from outcomes.

The only cross-game knowledge allowed is **scalar `Knobs`** (no data-derived
lookup tables). This applies to the optimizing agent too: it learns strategy
from win/rating outcomes, not from reading the formula or the reference docs.
`tests/test_policy_honesty.py` enforces the mechanical parts (no forbidden
imports, no pasted formula constants, scalars-only knobs).

The `baselines/` are *oracle* references that **are** allowed to use the full
data — solely to confirm the simulator reproduces known numbers. They are not
the optimized policy.

## Is the simulator faithful?

Yes — validated against independently-known results before trusting any
optimization (`tests/test_baselines.py`, runs only when `players.json` is
present):

- Loads **10,621 players across 180 valid (team, decade) pairs** (matches the
  game's data prep).
- **Greedy** baseline (max-OVR pick, no skips) ≈ **66.1 mean wins** — the firmest
  end-to-end check.
- **Champion** oracle (naive pick + hoarded re-spin) ≈ **70.0 mean wins**.
- 0% "did-not-finish": a valid lineup is always completable.

## Results — what the loop discovered (clean-room, formula-blind)

Each campaign ran a subagent that never saw the scoring formula or reference
answers, starting from an uninformed baseline and learning only from outcomes.

| Campaign (metric) | Result | Note |
|---|---|---|
| **mean wins** | ~70.7 wins | rediscovered: re-spinning weak offers is the big lever (~+3 wins); over-weighting defense hurts; all-around value beats chasing one stat |
| **mean OVR** | ~96.8 OVR (~70.7 wins) | ≈ the same policy as wins — below the 82 cap, wins is a monotone function of OVR, so they optimize alike |
| **P(82-0)** | **3.14%** perfect-season rate | 3.5× the 0.9% baseline, and above the reference's win-optimized champion (~2.7%) |

The P(82-0) champion is a pickier, reactive gambler: re-spin any offer whose best
usable player is below a hard quality bar, **including in the last rounds** —
spending your final skip to fix a weak fifth piece is what flips a near-miss into
a perfect season. Independently, the loop confirmed the reference doc's findings
it was never shown.

### A negative result (with out-of-sample validation)

A follow-up campaign tested whether a **roster/position-aware** policy (steer
toward scarce positions, e.g. centers) beats the simpler per-player one. It does
**not**: court position isn't the binding scarcity — offer quality is. The one
apparent gain (a round-aware skip bar, +0.08pp on seed 82) turned out to be
**seed-82 overfitting** — across 5 seeds it *lost* (mean −0.065pp). Lesson: a
gain under the noise floor isn't real until it holds on seeds you didn't tune
against. The simpler champion was kept; the experiment is preserved on the
`richer-policy-template` branch. (See `results/EXPERIMENTS.md`.)

## Setup

`players.json` is **not** committed (it's scraped game data, reproducible from
the site). To run the data-dependent parts:

1. Export `players.json` from the live site (DevTools → Application →
   localStorage `nba_players_local_cache`, or the Network request to
   `players_flat.json`) and drop it in the project root. The loader accepts a
   flat array or a `{...,"data":[...]}` cache wrapper.
2. (optional) `pip install pytest`

Without `players.json`, the scorer/matching/engine unit tests still run; the
faithfulness gate auto-skips.

## Use

```
python -m pytest tests -q                     # full suite (faithfulness gate runs if data present)
python -m harness.runner --baseline greedy    # reference baseline (~66.1 mean wins)
python -m harness.runner --baseline champion  # reference oracle  (~70.0 mean wins)
python -m harness.runner --policy policy       # evaluate the current champion policy
python -m harness.runner --log                 # evaluate + append the result to results/EXPERIMENTS.md
```

Drive the loop yourself (or point an AI agent at it): edit `policy/policy.py` →
re-run → keep/discard → log. `program.md` is the full protocol and rules.

## Layout

```
harness/    scoring.py data.py matching.py engine.py view.py evaluator.py runner.py   [FIXED]
policy/     policy.py             # the ONE file the optimizing agent edits            [AGENT]
baselines/  greedy.py champion.py # oracle references for validating the simulator     [FIXED]
tests/      scoring/matching/engine/data/honesty/baselines                             [FIXED]
program.md                        # instructions to the optimizing agent
results/    EXPERIMENTS.md         # the live research log (current: P(82-0) champion)
            EXPERIMENTS_wins_ovr.md / EXPERIMENTS_p82.md   # archived campaign logs
            champion_mean_ovr.py / champion_p82.py         # archived champions
players.json                      # game data — provide locally, gitignored
```

Status: complete. Simulator validated against known numbers; the auto-research
loop demonstrated across three objectives plus a falsified hypothesis. `master`
holds the P(82-0) champion (live `policy/policy.py`); the `richer-policy-template`
branch preserves the negative-result experiment.
