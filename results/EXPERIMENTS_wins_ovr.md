# EXPERIMENTS — the auto-research log

Append-only record of experiments (the thing you "wake up to"). The fixed budget
is `seed=82, games=20000` unless noted. `--log` runs append a one-line summary
below; promote notable runs into full blocks using the template in `program.md`.

## Runs

<!-- `python -m harness.runner --log` appends here -->

## Exp 00 — baseline (games=8000)
Hypothesis: starting policy, equal weights, never skip.
Diff: KNOBS all w_*=1.0, respin_margin=0, hoard_until_round=6.
Result: mean_wins=67.347  P(82-0)=0.90%
Decision: BASELINE
CHAMPION: Exp00 mean_wins=67.347

## Exp 01-13 — stat weight tuning
- E01 w_ppg=2.0 -> 66.431 DISCARD (over-weighting scoring hurts; equal weights already let ppg dominate by scale)
- E02 w_ppg=0.5 -> 67.383 ~noise
- E03 w_ppg=0.0 -> 63.023 DISCARD (ppg clearly matters)
- E04 rpg2 apg2 spg5 bpg5 -> 67.195 DISCARD (over-weighting defense hurts)
- E05 rpg1.3 apg1.3 spg1.5 bpg1.5 -> 67.471 keep-ish
- E06 rpg1.5 apg1.5 spg2.5 bpg2.5 -> 67.539 KEEP
- E07 spg4 bpg4 -> 67.400 DISCARD
- E08 rpg2 apg1 -> 66.462 DISCARD (apg matters a lot)
- E09 apg2.5 -> 67.490 ~noise
- E10 apg2.0 -> 67.694 KEEP (apg=2 best)
- E11 rpg2.0 -> 67.418 DISCARD (rebounds matter less)
- E12 spg3 bpg2 -> 67.648 ~noise; E13 spg2 bpg3 -> 67.593 ~noise
CHAMPION: Exp10 w=(1,1.5,2,2.5,2.5) mean_wins=67.694

## Exp 14-28 — re-spin / skip lever
- E14 enable skip (hoard=1, running_avg ref) -> 69.626 KEEP (skipping is the big lever)
- E15 margin=-5 (over-skip) -> 68.129 DISCARD; E16 margin=5 -> 69.680; E17 margin=10 -> 68.570
- E18 absolute threshold=50 (replace running_avg) -> 70.312 KEEP
- E19 thresh=60 -> 68.577; E20 thresh=45 -> 70.327; E21 thresh=53 -> 69.848
- E22 thresh=48 -> 70.664 KEEP (peak)
- E23 thresh=46.5 -> 70.471; E24 thresh=49 -> 70.460
- E25 prefer decade-skip -> 70.634 ~noise (skip-type doesn't matter)
- E26 LAST_SKIP_ROUND=4 (no skip rd5) -> 70.355 DISCARD (skipping last round helps)
- E27 slope=+3 pickier early -> 70.119 DISCARD
- E28 slope=-3 laxer early -> 69.606 DISCARD (flat threshold best; budget rarely binds)
CHAMPION: Exp22 thresh=48, w=(1,1.5,2,2.5,2.5) mean_wins=70.664

## Exp 29+ — OVR optimization (games=8000; metric switched to mean_ovr)
Baseline re-established: file had thresh=47 -> mean_ovr=96.632 (mean_wins=70.624).
- E29 thresh=52 -> ovr 95.979 DISCARD (pickier hurts OVR despite +P(>=80))
- E30 thresh=44 -> ovr 96.280 DISCARD (laxer hurts)
- E31 thresh=48 -> ovr 96.772 KEEP (mean_wins=70.734, P82=2.96%)
- E32 thresh=49 -> ovr 96.542 DISCARD (48 is peak)
- E33 w_ppg=1.2 -> ovr 96.075 DISCARD (over-weight scoring hurts)
- E34 w_ppg=0.8 -> ovr 95.758 DISCARD (ppg=1.0 right)
- E35 spg/bpg=2.0 -> ovr 96.528 DISCARD
- E36 spg/bpg=3.0 -> ovr 96.573 DISCARD (defense weights at 2.5 best)
- E37 SLOPE=+1 (pickier early) -> ovr 96.538 DISCARD
- E38 SLOPE=-1 (laxer early) -> ovr 96.583 DISCARD (flat bar best; budget rarely binds)
- E39 FLEX_BONUS=0 -> ovr 96.684 DISCARD (flex nudge helps slightly)
- E40 FLEX_BONUS=4 -> ovr 96.425 DISCARD (FLEX=2 best)
CHAMPION: Exp31 thresh=48, w=(1,1.5,2,2.5,2.5), FLEX=2 mean_ovr=96.772
- E41 relative-skip REL_GAP=20 (skip if >20 below best seen) -> ovr 96.695 DISCARD
- E42 REL_GAP=30 -> ovr 96.751 DISCARD (~noise; abs bar already captures bad offers)
- E43 BUDGET_BONUS=+3 (pickier w/ 2 skips) -> ovr 96.594 DISCARD (raises P82 to 3.2% but lowers mean)
- E44 BUDGET_BONUS=-3 (laxer w/ 2 skips) -> ovr 96.321 DISCARD
- E45 STAR_BONUS=+1 (favor single-stat ceiling) -> ovr 96.217 DISCARD
- E46 STAR_BONUS=-1 (penalize stars) -> ovr 93.088 DISCARD (big regression; balance over star is wrong)
- E47 w_apg=2.2 -> ovr 96.615 DISCARD (apg=2.0 best)
- E48 w_rpg=1.3 -> ovr 96.455 DISCARD (rpg=1.5 best)
- E49 thresh=47.5 -> ovr 96.684 DISCARD (48 confirmed peak; grid 44/47/47.5/48/49/52 all worse than 48)
- E50 prefer decade-skip over team-skip -> ovr 96.701 DISCARD (skip-type ~noise, team-first marginally better)
CHAMPION (final): Exp31 thresh=48, w=(1,1.5,2,2.5,2.5), FLEX=2, LAST_SKIP_ROUND=5, team-skip-first  mean_ovr=96.772

## Summary (OVR optimization, Exp 29-50)
The Exp22 wins-era champion (re-tuned thresh 47->48) already sits near a broad
plateau for mean_ovr. Net gain this campaign: 96.632 -> 96.772 (+0.14) from the
single threshold bump. Every structural lever explored (relative skip, budget-aware
threshold, round slope, star/balance bonus, skip-type preference, finer stat weights)
was noise or a regression. Key OVR-specific finding: raising the re-spin bar lifts
P(82-0)/P(>=80) (the ceiling) but LOWERS mean_ovr -- chasing perfect lineups trades
average for variance, so under OVR the policy should stay calibrated to the average,
not the ceiling. Linear box-score value with balanced (defense-leaning) weights and a
flat absolute re-spin bar remains the robust optimum.
