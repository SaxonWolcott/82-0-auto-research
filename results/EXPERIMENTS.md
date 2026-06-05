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

## ROSTER-AWARE CAMPAIGN (continuing from Exp 49). Baseline reconfirmed P=3.140%.

## Exp 50 — need bonus for covering open slots (+6 value)
Hypothesis: boost players who fill a still-open court slot (roster-aware).
Result: P=1.885% ovr=95.22. DISCARD (strong regression). Coverage bonus pulls picks toward weaker players; raw value already keeps lineup feasible.

## Exp 51 — constraint-cost skip, gap=8
Hypothesis: skip when position feasibility forces best feasible pick >8 below raw-best offer.
Result: P=3.135% ovr=96.27. DISCARD (flat, within noise — constraint rarely binds hard).

## Exp 52 — constraint-cost skip, gap=4
Result: P=3.145% ovr=96.25. DISCARD (flat).

## Exp 53 — roster-strength-adaptive bar, slope +0.3 (pickier when roster strong)
Result: P=2.815% ovr=96.20. DISCARD (regression).

## Exp 54 — roster-strength-adaptive bar, slope -0.3
Result: P=3.000% ovr=95.95. DISCARD (regression). Flat bar=48 robust in BOTH directions.

## Exp 55-59 — per-position grab premium (+5 value when that open slot is fillable)
Hypothesis: one court position may be scarce among elite players; grab it when offered.
Result: C=2.70% PG=2.77% SG=2.39% SF=2.87% PF=2.86%. ALL DISCARD. No position is scarce enough to override value-first picking; every premium regresses.

## Exp 60 — tiebreak prefers covering OWN open slots (then flexibility)
Result: P=3.075% ovr=96.27. DISCARD. Raw flexibility (len positions) beats narrowly covering open slots.

## Exp 61 — pickier EARLY (bar +6/+4/+2 in R1/2/3)
Result: P=2.665% ovr=95.10. DISCARD (strong regression). Burning skips early starves the high-leverage late rounds.

## Exp 62-72 — round-conditioned skip bar: bar += delta in rounds 4/5 (STATE-AWARE)
Hypothesis: be pickier in the last rounds (last chance to fix a weak piece), looser early.
Sweep P(82-0): R4/R5 = 4/4:3.195  6/4:3.220  8/4:3.200  10/4:3.160  6/2:3.220  6/6:3.195  4/2:3.195  2/4:3.140  8/2:3.200.
Broad plateau peak at R4=+6, R5=+2..4 -> 3.220%. KEEP R4=6,R5=4 (smooth ridge, not a lucky point; +0.08pp over 3.140 champ).
NOTE: this is the round-aware lever that worked. Pickier-late beats flat bar; pickier-early craters.

CHAMPION: Exp 65 — weights(1,1,2,4,4) bar=48 (+6 R4, +4 R5) hoard=5 flex-tol=3, P(82-0)=3.220%

## Exp 73-74 — add R3 bar bump (on top of R4=6,R5=4)
Result: R3=2 -> 3.100%; R3=4 -> 3.045%. DISCARD. Picky window is strictly rounds 4-5; tightening R3 wastes skips.

## Exp 75 — late two-skip extra pickiness (+6 if both skips held in R4/5)
Hypothesis: if you reach late rounds with both skips, be pickier (can afford 2 redraws).
Result: P=3.125%. DISCARD (regression). Hoarding/being greedy with held skips hurts; reactive spending wins.

## Exp 76 — zero flex-tol in late rounds (round-aware tiebreak)
Result: P=3.220% (==champ, ovr 96.04). NEUTRAL -> DISCARD (no P gain; keep simpler). Flex tiebreak rarely fires late.

## Exp 77-80 — re-sweep BASE bar with round tilt in place
Result: bar 44->2.580, 46->2.965, 48->3.220, 50->2.905, 52->2.565. Base bar=48 robustly optimal; round tilt sits on top.

## Exp 81-82 — position-constraint-cost skip, restricted to rounds 4-5
Hypothesis: late, skip when feasibility forces best feasible pick >gap below raw-best offer.
Result: gap=3 -> 3.210%; gap=5 -> 3.205%. DISCARD (slightly below 3.220 champ; constraint rarely binds).

## Exp 83 — CLEANUP: prune all DISCARDED roster-aware levers; keep round-bar tilt only
Result: P=3.220% ovr=96.013 wins=70.096. KEEP (reproduces exactly; simpler policy).

CHAMPION (FINAL, roster-aware campaign): weights(1,1,2,4,4), base bar=48, +6 bar in
round 4, +4 bar in round 5, hoard=5, flex-tol=3. P(82-0)=3.220% (was 3.140%, +0.08pp).

## ROSTER-AWARE CAMPAIGN SUMMARY
Question: does conditioning on the WHOLE game state (roster/positions/round/skips)
beat the per-player champion (3.140%)?

NEGATIVE on roster/position; POSITIVE on round.
- Roster/position-aware levers ALL FAILED or were neutral:
  * need-bonus for covering open slots (Exp 50): 1.885% -- big regression.
  * per-position scarcity grab premium, each of PG/SG/SF/PF/C (Exp 55-59): 2.39-2.87% -- all regress; no position is scarce enough among elites to override value.
  * tiebreak on covering OWN open slots (Exp 60): 3.075% -- raw flexibility beats it.
  * roster-strength-adaptive bar, both signs (Exp 53-54): 2.82/3.00% -- flat bar robust.
  * position-constraint-cost skip (Exp 51-52, 81-82): 3.14-3.21% -- flat/neutral; the feasibility constraint rarely binds hard because value-first picking already keeps lineups completable.
- The ONE lever that beat 3.140%: a ROUND-conditioned skip bar -- raise it +6 in round 4 and +4 in round 5 (Exp 62-72) -> 3.220%. Pickier-EARLY craters (2.665%, Exp 61); the high-leverage window is strictly rounds 4-5 (R3 tightening hurts, Exp 73-74).
Takeaway: the binding scarcity in this game is offer QUALITY over the draw, not
court POSITION. Per-player value + reactive skipping already handles feasibility;
the only state worth conditioning on is WHICH ROUND it is (spend pickiness late).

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
