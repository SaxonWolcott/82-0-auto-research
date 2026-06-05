# program.md — instructions for the optimizing agent

You are the researcher in an auto-research loop (the 82-0 analog of Karpathy's
`autoresearch`). Your job: **maximize P(82-0)** — the fraction of games that
reach a perfect 82-0 season — by iteratively editing **one file** and keeping
only changes that measurably help. You learn ONLY from your game outcomes —
nothing else.

Note: maximizing the *rate of perfect games* is a different objective from
maximizing the *average* rating. It typically rewards a higher-variance,
ceiling-chasing strategy (you care about how often you hit the very top, not
your average result). Discover what that takes from the outcomes.

## The game (the public rules a player can see)

- A game is **5 rounds**. Each round you are shown the players from a random
  (team, decade), and you **must pick one** and assign them a court position
  (PG/SG/SF/PF/C). Your final lineup must have all five distinct positions
  filled. (Positions don't change a player's value to you directly — they're a
  placement constraint.)
- You get **one team-skip and one decade-skip for the whole game** — re-spins
  that redraw the offer. Use them or save them as you see fit.
- After 5 picks the game grades your lineup; the very best lineups earn a
  perfect **82-0** season. Your objective is to reach 82-0 as often as possible.
  **You do not know the grading formula** — only that stronger lineups are more
  likely to be perfect.

## The one file you edit

`policy/policy.py` — and nothing else. It exposes exactly:

```python
def choose_action(view: PolicyView) -> Action: ...
KNOBS = Knobs(...)   # tuned scalars (your beliefs/levers)
```

## The metric and the budget

- **Metric:** `P(82-0)` — the fraction of games that reach a perfect season —
  over a FIXED seeded set of games. Higher is better. (`mean_ovr` and
  `mean_wins` are reported as secondary context.) Because perfect games are
  rare (a few percent), this metric is noisy: use a large `games` count and
  don't over-trust tiny differences.
- **Fixed budget (keep constant!):** `seed=82, games=20000`. Same games every
  time is what makes two experiments comparable — never change it mid-research.

Run one experiment:

```
python -m harness.runner            # evaluate the current policy
python -m harness.runner --games 4000   # quicker, noisier check
python -m harness.runner --log          # also append the result to results/EXPERIMENTS.md
```

The output line leads with `P(82-0)=...%` — that is the number to optimize.

## Rules of engagement (what you may know and see)

The policy is only ever handed a `PolicyView` — the same information a real
person sees while playing:
`offer` (the players in the drawn team-decade, **with their box-score stats**),
`offer_team`, `offer_decade`, `all_teams` / `all_decades` (the full set of teams
and decades that exist on the wheel — but NOT which combos are populated or who
plays for them), `roster` (your picks so far), `round_index`,
`team_skips_left` / `decade_skips_left`, `team_skip_possible` /
`decade_skip_possible`, `knobs`, and a per-game `cache` dict.

- **Read only `view` + `view.knobs`.** Write to `view.cache` to remember things
  you've seen **this game** (it is wiped between games).
- **No scoring system.** You do not know the grading formula. Do not import
  `harness.scoring`, do not call any scorer, do not hardcode stat weights.
  Decide using heuristics over the visible stats with tunable `KNOBS`, and
  discover good weights from win outcomes.
- **No hidden data.** Do not import `harness.data`/`harness.engine`, do not read
  `players.json`, do not build lookup tables over the full dataset. Cross-game
  knowledge lives only in scalar `KNOBS`.
- **Don't peek.** Do not read `harness/scoring.py`, `baselines/`, `README.md`,
  or the `*-reference.md` docs to shortcut the answer — the whole point is to
  discover strategy from experiments. The only helper you may use is
  `view.is_feasible(player)` (the visible position rule).
- The engine validates every action; an illegal pick/skip raises.

`tests/test_policy_honesty.py` enforces the mechanical parts of the above.

## Enlarging the policy (encouraged this campaign)

The current policy scores each offered player **in isolation** (a weighted sum of
that player's own stats) and re-spins on a single flat threshold. You are
explicitly encouraged to make decisions depend on the **whole game state**, not
just the lone player:

- **Roster/position context.** You can read your full `roster` and each offered
  player's eligible `positions`, and probe `view.is_feasible(player)`. Consider
  letting a player's value or the skip decision depend on *which positions your
  roster still needs and how hard they are to fill*, rather than treating
  position only as a yes/no feasibility gate. (Don't assume which positions are
  scarce — discover it from outcomes.)
- **State-dependent skipping.** The re-spin choice may depend on the round,
  remaining skips, and how strong your roster already is — not just the current
  offer.
- **Within-game memory.** Use `view.cache` to track what you've seen this game.

These are still bound by every rule above (no formula, no dataset, scalars-only
cross-game knowledge). The point of this campaign is to test whether a
roster-aware policy beats the current per-player one — so prefer hypotheses that
use game state the current policy ignores, and let the P(82-0) numbers decide.

## Keep / discard protocol

1. Read this file and the latest `results/EXPERIMENTS.md` (your own past runs).
2. Form ONE hypothesis; make a small, reviewable edit to `policy/policy.py`
   (e.g. change a weight in `KNOBS`, or when you re-spin).
3. Run `python -m harness.runner --log`.
4. If `P(82-0)` beats the current best by more than noise, **keep** the edit as
   the new champion; otherwise **revert** `policy/policy.py`. Keep a copy (or git
   commit) of the champion before each edit so you can revert.
5. Append an entry to `results/EXPERIMENTS.md` (template below). Repeat.

## Experiment log template

```
## Exp NN — short title            (seed=82, games=20000)
Hypothesis: what you changed and why
Diff: one-line summary of the policy.py change / knob values
Result: P(82-0)=..%  mean_ovr=..  mean_wins=..  P(>=80)=..%
Decision: KEEP (prev best ..)  |  DISCARD (regression)
Notes: observations
```

One experiment per iteration; small diffs.
