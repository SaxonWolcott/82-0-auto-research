# EXPERIMENTS — the auto-research log

Append-only record of experiments (the thing you "wake up to"). The fixed budget
is `seed=82, games=20000` unless noted. `--log` runs append a one-line summary
below; promote notable runs into full blocks using the template in `program.md`.

**Current objective: maximize `P(82-0)`** (the perfect-season rate). Prior
campaigns optimizing mean wins / mean OVR are archived in
`results/EXPERIMENTS_wins_ovr.md`.

## Runs

<!-- `python -m harness.runner --log` appends here -->

## Exp 00 — reset baseline            (seed=82, games=20000)
Hypothesis: record starting point (equal weights, never skip).
Diff: KNOBS all w=1.0, respin_margin=0, hoard_until_round=6.
Result: P(82-0)=0.885%  mean_ovr=92.577  mean_wins=67.267  P(>=80)=1.94%
Decision: BASELINE (champion).
CHAMPION: Exp 00, P(82-0)=0.885%

## Exp 01 — ppg weight 2.0
Diff: w_ppg=2.0. Result: P=0.720% ovr=91.45. DISCARD (scoring-heavy hurts).

## Exp 02 — ppg weight 0.5
Diff: w_ppg=0.5. Result: P=0.865% ovr=92.62. DISCARD (~baseline).

## Exp 03 — boost def stats
Diff: w_apg=2,w_spg=4,w_bpg=4. Result: P=0.905% ovr=92.71. weak KEEP (within noise, but direction).

## Exp 04 — push def harder
Diff: w_rpg1.5,apg3,spg8,bpg8. Result: P=0.840% ovr=92.27. DISCARD (too far).

## Exp 05 — enable skip, absolute bar=45, hoard_until_round=4
Hypothesis: re-spin offers below an absolute quality bar (ceiling chasing).
Diff: rewrote choose_action to skip if best_value<respin_margin in rounds<=hoard. bar=45,hoard=4.
Result: P=1.795% ovr=95.25 wins=69.49. KEEP (prev 0.905). Big jump — skipping is the key lever.

## Exp 06 — bar=55
Result: P=2.075% ovr=94.55. KEEP.

## Exp 07 — bar=65
Result: P=1.325% ovr=93.23. DISCARD (too picky, wastes skips).

## Exp 08 — bar=58
Result: P=1.840% ovr=94.17. DISCARD.

## Exp 09 — bar=52
Result: P=2.305% ovr=95.17 wins=69.41. KEEP.

## Exp 10 — bar=50
Result: P=2.495% ovr=95.56. KEEP.

## Exp 11 — bar=48
Result: P=2.530% ovr=95.91 wins=70.02. KEEP.

## Exp 12 — bar=46
Result: P=2.070% ovr=95.50. DISCARD (real sensitivity, 48>46).

## Exp 13 — hoard_until_round=5 (allow round-5 skip), bar=48
Hypothesis: skipping a weak final-round offer should help the ceiling.
Result: P=2.980% ovr=96.21 wins=70.26. KEEP (prev 2.530). Last-round skips matter.

## Exp 14 — hoard=5, bar=52
Result: P=2.425% ovr=95.19. DISCARD.

## Exp 15 — hoard=5, bar=44
Result: P=2.085% ovr=95.89. DISCARD (low bar wastes skips early).

## Exp 16 — hoard=5, bar=49
Result: P=2.810% ovr=95.79. DISCARD (~48).

## Exp 17 — equal weights (1,1,1,1,1), bar=40, hoard=5
Hypothesis: do def-tilted weights still beat equal under skipping?
Result: P=2.675% ovr=95.26. DISCARD (def-tilt 2.980 wins).

## Exp 18 — equal weights, bar=42
Result: P=2.315% ovr=94.68. DISCARD.

CHAMPION: Exp 13, weights(1,1,2,4,4) bar=48 hoard=5, P(82-0)=2.980%

## Exp 19 — w_bpg=6
Result: P=2.630% ovr=95.82. DISCARD.

## Exp 20 — weights(1,1,2,3,3) bar=44
Result: P=2.425% ovr=96.19. DISCARD.

## Exp 21 — decade-skip first
Result: P=2.905% ovr=96.22. DISCARD (~champ, order irrelevant).

## Exp 22 — pickier (+5 bar) while 2 skips held
Result: P=2.830% ovr=95.61. DISCARD.

## Exp 23 — bar rises with round (+3/rnd)
Result: P=2.515% ovr=95.43. DISCARD.

## Exp 24 — bar falls with round (52->44)
Result: P=2.580% ovr=95.47. DISCARD.

## Exp 25 — bar=47
Result: P=2.815% ovr=96.10. DISCARD (48 is a real local peak).

CHAMPION still Exp 13: weights(1,1,2,4,4) bar=48 hoard=5, P=2.980%

## Exp 26 — w_rpg=2, bar=52
Result: P=2.115% ovr=95.80. DISCARD.

## Exp 27 — w_ppg=0.6, bar=40
Result: P=2.625% ovr=95.51. DISCARD (ppg=1 is right).

## Exp 28 — position-flexibility tiebreak (tol=1)
Hypothesis: among near-equal players, prefer more position-flexible to avoid forced weak late picks.
Diff: pick = max over {value>=best-tol} by (len(positions), value). tol=1.
Result: P=3.100% ovr=96.28 wins=70.32. KEEP (prev 2.980).

## Exp 29 — flexibility tiebreak tol=3
Result: P=3.140% ovr=96.29 wins=70.33. KEEP.

## Exp 30 — flexibility tiebreak tol=6
Result: P=2.860% ovr=95.76. DISCARD (too much value sacrificed).

## Exp 31 — tol=3, bar=50
Result: P=2.870% ovr=95.74. DISCARD.

## Exp 32 — tol=3, bar=46
Result: P=2.705% ovr=96.24. DISCARD.

CHAMPION: Exp 29 — weights(1,1,2,4,4) bar=48 hoard=5 flex-tol=3, P=3.140%

## Exp 33 — +8 bar when 2 skips held
Result: P=2.745% ovr=95.44. DISCARD (burning skips early hurts).

## Exp 34 — flex tol=4
Result: P=3.045% ovr=96.21. DISCARD (~tol=3).

## Exp 35 — w_apg=2.5, bar=49
Result: P=2.685% ovr=95.94. DISCARD.

## Exp 36 — spg=5,bpg=3
Result: P=2.960% ovr=95.98. DISCARD.

## Exp 37 — spg=3,bpg=5
Result: P=3.085% ovr=96.07. DISCARD (~champ; symmetric fine).

## Exp 38 — raise bar +4 when roster avg strong
Result: P=2.720% ovr=95.63. DISCARD (conditional greed wastes skips).

## Exp 39 — cap ppg contribution at 25
Hypothesis: discount mega-scorers toward balance.
Result: P=2.885% ovr=95.97. DISCARD. NOTE: capping ppg HURTS -> raw scoring is genuinely rewarded (linear, unbounded).

## Exp 40 — w_ppg=1.3, bar=54
Result: P=2.815% ovr=96.12. DISCARD (ppg=1.0 is the balance point).

## Exp 41 — w_rpg=1.3, bar=51
Result: P=3.160% ovr=96.25. DISCARD (tie w/ champ, <0.15pp).

## Exp 42 — w_rpg=1.6, bar=54
Result: P=3.020% ovr=96.14. DISCARD (no trend).

## Exp 43 — re-confirm champion (determinism check)
Result: P=3.140% ovr=96.290 wins=70.326. Reproduces exactly.

## Exp 44 — round-5 bar +5
Result: P=3.165% ovr=96.22. DISCARD (<0.15pp, noise).

## Exp 45 — round-5 bar +10
Result: P=3.105% ovr=96.14. DISCARD.

## Exp 46 — flex tol=2
Result: P=3.135% ovr=96.29. DISCARD (~tol=3; plateau 2-4).

## Exp 47 — w_apg=1.5, bar=46
Result: P=2.990% ovr=96.09. DISCARD (apg=2 is right).

## Exp 48 — hoard_until_round=3 (no skip rounds 4-5)
Hypothesis: are late-round skips really needed?
Result: P=2.275% ovr=95.51. DISCARD. STRONG signal: forbidding rounds 4-5 skips craters P(82-0) -> late skips (fixing a weak final piece) are the most valuable.

## Exp 49 — w_rpg=1.3, bar=51 (re-test marginal candidate)
Result: P=3.160% ovr=96.25. DISCARD (consistent +0.02pp but below 0.15pp noise bar; kept clean champion to avoid single-seed overfit).

CHAMPION (FINAL): Exp 29 — weights(ppg1,rpg1,apg2,spg4,bpg4) bar=48 hoard=5 flex-tol=3, P=3.140%

## SUMMARY
Baseline (Exp 00): P(82-0)=0.885%, mean_ovr=92.58, mean_wins=67.27.
Champion (Exp 29): P(82-0)=3.140%, mean_ovr=96.29, mean_wins=70.33.  (3.5x the baseline perfect-season rate.)

Levers, by impact:
- HUGE: re-spin any offer whose best feasible player is below an absolute quality
  bar (0.885 -> ~2.0%). Allowing skips in EVERY round incl. 4 & 5 (hoard=5) is
  critical (Exp 13 +0.45pp; Exp 48 shows removing late skips costs ~0.7pp).
- MEDIUM: bar height has a sharp peak at 48 (too low wastes skips on mediocre
  offers; too high exhausts skips and forces bad picks). Reactive-only spending
  beats any scheme that gets greedier with spare skips or a strong roster.
- SMALL but real: position-flexibility tiebreak (among near-equal players pick the
  more position-flexible one) +0.16pp; avoids forced weak late picks.
- FLAT: stat weights plateau around (1,1,2,4,4) — mild defense tilt beats both
  equal weights and scoring-heavy. ppg=1 is the balance point (capping or
  lowering ppg hurts; raising it hurts). spg/bpg symmetric.

Ceiling vs average: the dominant ceiling lever is being a much pickier gambler —
re-spinning aggressively (and especially late) trades a lower average for far more
perfect seasons. The clearest flip: at high bars (e.g. 55-65) mean_ovr keeps
falling while P(82-0) is non-monotone, and the BEST P(82-0) bar (48) sits where an
average-maximizer would already think it is "too picky." Hoarding skips for safety
(an average-friendly instinct) is exactly wrong here — spending the last skip on a
weak fifth piece is what flips a near-miss into an 82-0.

---

## Richer-template campaign — NEGATIVE RESULT (validated out-of-sample)

Tested (on branch `richer-policy-template`) whether a ROSTER/POSITION-AWARE policy
beats the per-player champion for P(82-0). It does not.

- Every roster-/position-aware lever regressed or was neutral: open-slot value
  bonus, per-position grab premium (C/PG/SG/SF/PF), roster-strength-adaptive skip
  bar, need-based stat weighting, open-slot tiebreak.
- The only nominal gain was a *round-aware* skip bar (pickier in rounds 4-5):
  3.140% -> 3.220% on seed 82. But that is below the ~0.15pp noise floor, so we
  validated it on 5 seeds:

  seed |  round-aware | flat-bar |  diff
   82  |    3.220%    |  3.140%  | +0.080
    7  |    3.160%    |  3.135%  | +0.025
   13  |    3.455%    |  3.620%  | -0.165
   99  |    3.040%    |  3.145%  | -0.105
  123  |    3.145%    |  3.305%  | -0.160
  mean diff: -0.065pp  => round-aware LOSES out-of-sample (seed-82 overfit).

Conclusion: court position is NOT the binding scarcity; offer quality across the
random draw is. Value-first picking + reactive late skipping already keeps lineups
feasible, so steering toward "needed" positions only pulls picks off the
value-maximizing player. The simpler flat-bar champion (Exp 29) is kept as the
P(82-0) champion. Lesson: a single-seed gain under the noise floor must be checked
on other seeds before it is believed.

CHAMPION (unchanged): Exp 29 — weights(ppg1,rpg1,apg2,spg4,bpg4), bar=48, hoard=5,
flex-tiebreak tol=3, P(82-0)=3.140%.
