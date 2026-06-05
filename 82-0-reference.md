# 82-0.com — Reverse-Engineering Reference

Everything we extracted from the 82-0.com client JS, plus the co-pilot tool design and the
optimization agenda. **This file is self-contained: a future session should not need to revisit
the site's source.** The working implementation of the scoring also lives in `82-0-copilot.html`
(readable JS), and this doc is the spec behind it.

Source of truth: the site is a Next.js app; all logic runs client-side. Scoring lives in one
Turbopack module (id `89050`); game flow + UI in chunk `432ff3523e5a81d0.js`; data loading in
module `23902`. Extracted/verified June 2026.

---

## 1. The game in one paragraph

You build a 5-man lineup over **5 rounds**. Each round a wheel lands on a random **(team, decade)**;
you pick one player from that team-decade and place them on a court position. Your five players'
box-score stats are converted to a **Team OVR** number, which maps to an NBA **season record**
(82-0 = perfect) and a letter grade. You get limited **re-spins**. Two play modes (Classic / HoopIQ)
differ only in whether stats are visible while drafting — **they do not change scoring.**

---

## 2. Data

- **File:** `players.json` — a flat array (~10,932 rows; ~10,621 after the game's filters).
- **Fields per player:**
  `team, player, pos, ppg, rpg, apg, spg, bpg, positions[], id, baseSlug, era`
  - `era` ∈ `1950s…2020s`. `positions` is the array of slots the player may occupy.
  - `pos` is the single primary position; `positions` is authoritative for eligibility.
- **`spg`/`bpg` are `null`** for players before steals/blocks were tracked (1973-74 season).
  Treated as 0 / excluded by the scoring (see §4.3).
- **Source & cache:** fetched from Firebase
  `firebasestorage.googleapis.com/.../players_flat.json`, cached in `localStorage` key
  `nba_players_local_cache` (version `v2`, 7-day TTL).
- **30 teams**, modern franchise abbreviations (ATL, BKN, BOS, … WAS).

### Data prep the game applies (replicate this)
- **Decades used:** `["1960s","1970s","1980s","1990s","2000s","2010s","2020s"]`.
  The data also contains **1950s**, but the spinner's decade list excludes it, so **1950s combos
  are never offered** — drop them.
- `positions` is filtered of `"nan"`/null; players with no valid position are dropped.
- Players are kept only if `ppg/rpg/apg/spg/bpg` are not NaN (`null` → treated as 0 via `?? 0`).

---

## 3. Game mechanics (verified from code)

### 3.1 Modes / flags (these are independent)
| Flag in code | UI name | What it does | Affects scoring? |
|---|---|---|---|
| `ballKnowledgeMode` | **HoopIQ** | Hides stats during the draft (`hideStats`) | **No** |
| (neither) | **Classic** | Stats visible/sortable while drafting | **No** |
| `testModeTeamSelection` | **Team Draft** | Skip the roulette, pick teams directly | No (draft flow only) |
| `testMode` | (dev toggle) | Uses a *test* Firebase project, ratings always visible, unlocks Team Draft. **This is the flag passed as the 2nd arg to `calculateTeamResult`** | **YES — it switches scoring to the "advanced" formula (§5)** |

**Key consequence:** the public game (Classic *and* HoopIQ) always runs `testMode = false`, i.e. the
**simple/box-score formula (§4)**. The fancy era-adjusted formula (§5) only runs in the developer
`testMode` and is effectively dead code for players.

### 3.2 The spin
- Each round the wheel samples **uniformly at random over all _valid_ (team, decade) pairs**, where
  valid = `getPlayersByTeamAndDecade(team, decade).length > 0`. Impossible combos (franchise didn't
  exist that decade) are **never generated**.
- Because each *pair* is equally likely, franchises with more decades of history appear more often.

### 3.3 The pick & placement
- You **must** pick one player each round (you cannot pass; only re-spin).
- Players already on your roster are removed from the pool.
- Placement rule: `canPlayerPlayPosition(player, slot) && slot is empty`. You may only drop a player
  into an **empty position that is in their `positions` array**.
- **Position has NO effect on score** in the shipped formula — it is purely a feasibility constraint
  (you must end with all five distinct positions PG/SG/SF/PF/C filled).

### 3.4 Swaps
- `canSwapPositions(roster, A, B)`: you may swap the players in two slots if each can play the
  other's slot (an empty slot counts as a legal "move" target if the moving player is eligible).
- **Multiple swaps per turn are allowed.** With ≥1 empty slot as scratch space, you can rearrange
  into any valid arrangement. So the only real constraint is: **your 5 players must admit a perfect
  matching to the 5 positions** (Hall's condition). Order/slots during the draft don't matter for
  the final lineup's validity.

### 3.5 Re-spins ("skips")
- **One team-skip + one decade-skip per _game_** (the used-flags persist across all 5 rounds; they
  are *not* per-round). **Both disabled in Hard Mode.**
- **Team-skip:** locks the current decade, excludes the current team → redraws a different team that
  has players in that decade. If no other valid team exists in that decade, it **silently bails**
  (no-op).
- **Decade-skip:** locks the current team, excludes the current decade → redraws a different decade
  for that team. Bails if the team has no other valid decade.
- You trigger a skip **after seeing the offer, before picking**; the redraw is **random** (you can't
  target a result). After a successful redraw the locks/excludes clear, so you **can chain both
  skips in one round** (team-skip then decade-skip) — at the cost of spending your whole skip budget.

---

## 4. Shipped scoring (Classic / HoopIQ — `testMode = false`)

This is the formula the public game actually uses. **Position is ignored.** It's a weighted sum of
the five players' raw box-score totals.

### 4.1 Constants
```
weights      W = { ppg:0.46, rpg:0.25, apg:0.18, spg:0.07, bpg:0.04 }
denominators D = { ppg:133.4, rpg:39.7, apg:29.3, spg:6.1,  bpg:3.2  }
```

### 4.2 Team OVR
```
sumPPG = Σ ppg over the 5 players      (same for rpg, apg)
adjSPG, adjBPG = see §4.3

teamOvr = round( 100 * (
      sumPPG / 133.4 * 0.46
    + sumRPG /  39.7 * 0.25
    + sumAPG /  29.3 * 0.18
    + adjSPG /   6.1 * 0.07
    + adjBPG /   3.2 * 0.04
  ) * 10 ) / 10           // rounded to 1 decimal
```
The PPG/RPG/APG terms are **linear and per-player additive** (a player's contribution is independent
of teammates — cacheable). The SPG/BPG terms are **not** (see §4.3).

### 4.3 Steals/blocks adjustment (`adjustSpgBpg`)
```
adjSPG = (Σ spg over players with spg > 0) * (count_with_spg>0 > 0 ? 5/count : 1)
       = 5 * mean( spg of players who have spg > 0 )      // 0 if nobody has steals
adjBPG = analogous with bpg
```
- Players with `spg == 0` or `null` are **excluded** from the count and sum, then **imputed the
  team's average** of the players who do have the stat (because the term is `5 × mean`).
- This **couples players together** — a player's marginal steal/block value depends on how many
  teammates have nonzero values. See quirks in §6.

### 4.4 Record & grade
```
wins   = round( 82 * min(teamOvr/110, 1) ^ 1.15 )
losses = 82 - wins
```
- **82-0 requires `teamOvr ≥ 110`.**

Win → grade table (`getTeamGradeFromWins`, first match wins):
| min wins | grade | label | color |
|---|---|---|---|
| 80 | S  | PERFECT   | #a855f7 |
| 72 | A+ | HISTORIC  | #22c55e |
| 62 | A  | DYNASTY   | #22c55e |
| 57 | B  | CONTENDER | #3b82f6 |
| 50 | C  | PLAYOFF   | #f59e0b |
| 40 | D  | LOTTERY   | #64748b |
|  0 | F  | TANKING   | #ef4444 |

### 4.5 Useful derived sensitivities
Substituting `adjSPG = 5·meanSPG`, `adjBPG = 5·meanBPG` into §4.2:
```
steals term in teamOvr = 5.74 * mean(nonzero spg)     // 100*0.07/6.1 * 5
blocks term in teamOvr = 6.25 * mean(nonzero bpg)     // 100*0.04/3.2 * 5
```
So OVR depends only on the **mean** of the nonzero defensive values, not the count.

---

## 5. Advanced scoring (dev `testMode = true` only — NOT used by the public)

Documented for completeness. Uses per-player ratings + geometric mean; rewards era-relative
performance, position fit, versatility, and a hardcoded defensive-legends list.

### 5.1 Per-player rating `calculatePlayerRating(player, advanced)`  (0–100)
```
a = advanced ? 1.25 : 1
benchmark = eraBenchmark[player.decade]            // §5.2
n = 0
if advanced:
    w = positionWeights[player.positions[0] or pos or "SF"]   // §5.3 (a copy)
    # redistribute weight of any missing spg/bpg onto ppg/rpg/apg, zero the missing ones
    for stat in [ppg,rpg,apg,spg,bpg] with value v (skip null/NaN):
        ratio = v / benchmark[stat]
        if ratio > 1: ratio = ratio ^ a       # amplify above-benchmark
        n += w[stat] * ratio
else:   # simple per-player rating (used for display, NOT team scoring)
    for stat in [ppg,rpg,apg,spg,bpg]: n += v / benchmark[stat]

base = 60 + 40*n
versatilityBonus = (numPositions - 1) * (advanced ? 3 : 2)
defenseBonus     = advanced && player in DEFENSIVE_LEGENDS ? 2.5 : 0
rating = min(100, round((base + versatilityBonus + defenseBonus) * 10) / 10)
```

### 5.2 Era benchmarks (elite stat line per decade)
| decade | ppg | rpg | apg | spg | bpg |
|---|---|---|---|---|---|
| 1960s | 30 | 18 | 8  | 1.8 | 1.8 |
| 1970s | 28 | 13 | 9  | 2.0 | 2.0 |
| 1980s | 28 | 11 | 11 | 2.2 | 2.0 |
| 1990s | 27 | 11 | 9  | 2.0 | 2.0 |
| 2000s | 27 | 11 | 9  | 2.0 | 2.0 |
| 2010s | 28 | 11 | 9  | 1.8 | 1.8 |
| 2020s | 28 | 11 | 9  | 1.8 | 1.8 |

### 5.3 Position weights
| pos | ppg | rpg | apg | spg | bpg |
|---|---|---|---|---|---|
| PG | .40 | .10 | .35 | .10 | .05 |
| SG | .45 | .10 | .20 | .20 | .05 |
| SF | .45 | .15 | .20 | .15 | .05 |
| PF | .40 | .30 | .10 | .10 | .10 |
| C  | .40 | .35 | .10 | .05 | .10 |

### 5.4 Defensive legends (+2.5 in advanced mode, matched lowercase)
larry bird, tim duncan, kevin durant, magic johnson, shaquille o'neal, hakeem olajuwon,
bill russell, kobe bryant, oscar robertson, karl malone, kevin garnett, isiah thomas,
tony parker, manu ginobili, draymond green, scottie pippen, dennis rodman, stephen curry,
nikola jokic, dirk nowitzki.

### 5.5 Advanced team result
```
ratings = players.map(p => calculatePlayerRating(p, true))
teamOvr = round( 1.1 * geometricMean(ratings) * 10 ) / 10
wins    = round( 82 * min(teamOvr/110, 1) ^ 2.2 )      // note steeper exponent (2.2 vs 1.15)
```
Geometric mean ⇒ one weak player hurts disproportionately (can't be carried).

### 5.6 Player-rating grade tiers (`getGrade`, for the 0–100 rating; display only)
| min | grade | label | 
|---|---|---|
| 97 | S | GOAT |
| 91 | A | All-Time Great |
| 85 | B | Elite |
| 78 | C | Solid |
| 70 | D | Average |
| 0  | F | Weak |

---

## 6. Quirks & exploits (the important insights)

1. **Classic vs HoopIQ score identically.** Same lineup → same record. HoopIQ only hides stats while
   drafting (a knowledge test). The co-pilot is your stat source in HoopIQ.
2. **Position is irrelevant to the shipped score.** It only constrains feasibility (fill all 5
   distinct slots). No versatility bonus in the public game.
3. **The era-adjusted formula is dev-only.** All those era benchmarks / position weights /
   defensive-legends bonuses (§5) never run for players.
4. **Steals/blocks normalization is "5 × mean of nonzero":**
   - Missing/zero defenders are imputed your *lineup's* average (NOT an era average).
   - **Generous & exploitable:** one steal/block specialist projects across all 5 slots
     (1 player with spg>0 + 4 zeros → adjSPG = 5 × that player's spg).
   - **A little defense can be worse than none:** a player whose spg/bpg is *below* your current
     nonzero average drags the mean down → negative marginal defensive contribution, whereas a
     true 0.0 is neutral (excluded). Break-even = your current nonzero mean. Measured example:
     roster averaging 1.0 bpg, identical 5th player → 0.0 blocks adds +11.9 OVR, **0.2 blocks adds
     only +10.9** (and 1.0 blocks also +11.9). So 0.0 ties the average and beats 0.2.
   - All-zero lineup → defensive term is exactly 0 (the `5/count` guard).
   - Steals weight (0.07) > blocks (0.04), but blocks' smaller denominator makes per-unit-of-mean
     sensitivity slightly higher (6.25 vs 5.74).
5. **82-0 needs teamOvr ≥ 110.** Whether that's reachable under random offers is an open question (§8).

---

## 7. The co-pilot tool

- **Files:** `82-0-copilot.html` (the built single-file app — open in a browser, works offline).
  Build inputs: `copilot-template.html` + `players.json`.
- **Rebuild:** `node -e 'const fs=require("fs");
  fs.writeFileSync("82-0-copilot.html", fs.readFileSync("copilot-template.html","utf8")
  .replace("__PLAYERS_JSON__", fs.readFileSync("players.json","utf8").trim()))'`
  (embeds the JSON inline so the file is self-contained; ~3.4 MB).

### What it implements
- **Exact §4 scoring** (verified to the decimal against the extracted formula).
- **Pick ranking by _naive additive value_** (`playerValue` = PPG/RPG/APG only, the champion metric;
  see EXPERIMENTS #14/#24 — ranking by full marginal OVR over-values the first defender via the
  `5×mean` spg/bpg term and loses ~1 win). The actual marginal Team-OVR each pick adds is still shown
  in the **+OVR** column for reference.
- **Feasibility** via bipartite **maximum matching** (augmenting paths). Picks that would make a
  full 5-position lineup impossible are greyed out / disabled.
- **`planPlacement` (augmenting path):** when a pick needs rearrangement, it computes and **shows the
  exact swap sequence** (e.g. *"via: Pettit PF→C"*; multi-swap chains too), shortest-plan-first, and
  the **Pick button executes the swaps + placement** automatically. Models "unlimited swaps per turn"
  using the empty slot as scratch space.
- **Re-spin advisor:** shows current best feasible pick value vs `E[value after team-skip]` (avg over
  other valid teams in this decade) and `E[value after decade-skip]` (avg over other valid decades
  for this team), plus `P(beat)`. Recommends Pick / Re-spin Team / Re-spin Decade. Gated when a skip
  is spent or the game would no-op it. **Threshold `MARGIN = 0.6` with a round≥3 hoard gate**
  (EXPERIMENTS #4/#5/#24): in rounds 1–2 it advises Pick (HOARD) even when a re-spin looks better,
  since skips pay off more late. EV is keyed on the same naive `playerValue` as the pick ranking.

### What it does NOT yet do (known gaps)
- **No reward for position flexibility / scarce-slot management.** Flexibility is used only as a hard
  feasibility gate, never as positive option value (see §8 #9–12). Two equal-OVR picks rank equal
  even if one is single-position and one is versatile.
- **Re-spin advisor is a myopic EV heuristic** plus a fixed round≥3 hoard gate, not the true
  multi-round optimal-stopping policy (no continuously computed option-value of holding a skip). The
  round gate captures most of the hoarding gain (EXPERIMENTS #23: a flat margin recovers ~all of it).
- **No Monte-Carlo / lookahead** of any kind.

---

## 8. Optimization research agenda (what simulations should answer)

Goal: go from "good heuristic" to "fully optimized." Headline metrics throughout:
**mean wins, P(≥80 wins), P(82-0), OVR.** Tags: *(calc)* = direct computation, *(sim)* = needs
simulation/DP.

### Baseline & ceiling
1. *(calc)* **Unconstrained optimum** — best legal 5-man lineup if you could pick anyone; its OVR/record. Is 82-0 (OVR ≥ 110) even reachable?
2. *(sim)* **Greedy baseline distribution** — record distribution under the tool's current default policy.
3. *(sim/DP)* **Realistic ceiling** — best expected record under *optimal* play given random offers. Gap vs #2 = value of optimizing.

### Re-spin policy (biggest lever)
4. *(sim)* **Optimal pick-vs-skip threshold** — and whether it must depend on round + roster state.
5. *(sim)* **Hoard vs. spend** — save skips for later rounds or use early? Option value.
6. *(sim)* **Team-skip vs. decade-skip value** — which is worth more, and when (e.g. glory franchise in a weak decade → decade-skip).
7. *(sim)* **Chaining** — is burning both skips on one round ever optimal?
8. *(sim)* **Value of skips** — expected-wins delta vs never skipping (also answers Hard Mode's cost).

### Position flexibility & scarce-slot management
9. *(sim)* **What is flexibility worth?** Expected-win value of a multi-position player vs an equal-stat single-position one. (Hunch: < 1 win.)
10. *(sim)* **Cost of leaving C/PF late** — the forced-weak-pick risk.
11. *(sim)* **Scarce-slot premium** — how many OVR points to pay to grab a C-eligible player early.
12. *(sim)* **Optimal position-fill order/priority**, if any.

### Pick selection
13. *(sim)* **Greedy regret** — how often max-OVR loses to a slightly lower pick (flexibility/scarcity), and by how much.
14. *(sim)* **Steals/blocks quirk impact** — does exploiting §6.4 measurably change records?
15. *(sim)* **Roster-depth signal** — does a team-decade's depth (beyond its best player) matter for re-spin calls?

### Game-structure facts → lookup tables
16. *(calc)* **Team-decade quality map** — expected best-pick value for every valid (team, decade). Powers re-spin decisions.
17. *(calc)* **Offer-quality distribution** — frequency of great / mediocre / "trap" draws.
18. *(calc)* **Offer frequency** — how often each team/decade is served (uniform over valid pairs).
19. *(calc)* **Anchor players** — highest-marginal must-picks and their reachability.
20. *(calc)* **C-eligible elite supply** — scarcity map for centers across eras.

### Constraint / mode variants
21. *(calc)* **Classic vs HoopIQ** — confirm optimal targets are identical (scoring is the same).
22. *(sim)* **Hard Mode** — optimal play with skips disabled; ceiling drop.
23. *(sim)* **Policy robustness** — does a simple rounded rule capture ~all the gains?

### Deliverable
24. **Compact, human-followable optimal policy** — pick/skip rules by round + state recovering nearly all achievable wins.
25. **Bottom line** — expected wins and P(82-0) under optimal vs greedy.

**Suggested order:** build a faithful simulator (random-offer generator using the uniform-over-valid-pairs
rule + pluggable policy + §4 scoring) → #1–2 → re-spin sweep #4–8 → flexibility/scarcity #9–14 →
lookup tables #15–20 → distill optimal policy #24–25.

---

## 8.A Answers (from the simulator — see `results/EXPERIMENTS.md`)

Built in `sim/` + `analysis/`; Monte-Carlo over the real `players.json`, seeded/reproducible.

- **#1 Ceiling:** unconstrained best is **OVR 139.4** (Oscar / Jordan / Baylor / Pettit / Wilt) — 82-0
  (OVR≥110) is reachable with huge margin. **Random offers, not talent, are the binding constraint.**
- **#2 Greedy baseline:** ~**66.1 mean wins**, P(82-0) **0.77%**, **DNF ≈ 0%**.
- **#4/#8 Re-spin is the biggest lever: ~+2.6 wins.** Optimal margin is a broad flat plateau
  (m ∈ [0.4,1.5]); the copilot's 0.4 is already near-optimal (nudge toward ~0.6–0.8).
- **#5/#6/#7 Skips:** use **both** (each ≈ independent); **team-skip ≳ decade-skip**; **hoard them to
  round ≥3** (best skip rule, +0.4 over spend-early). Chaining is irrelevant.
- **#9/#13 Flexibility:** worth **<0.2 wins** — keep it a hard feasibility gate, not a scored bonus.
- **#10 Leaving C late:** no DNF risk (you can always complete a lineup); cost is only mild OVR.
- **#14 Steals/blocks quirk (counter-intuitive):** ranking picks by **naive additive** box score
  (ignoring spg/bpg) **beats** the marginal-OVR pick by **~1 win** — the `5×mean` defensive term
  over-rewards the first defender. Don't pay for defense.
- **#16–20 Lookups:** 180 valid pairs, uniform 0.556% each; best draws are 1960s Wilt/Russell/Oscar
  + modern Jokić/Giannis/Luka; elite-C scarcity is a 1960s–70s *quality* (not quantity) cluster.
- **#21 Classic = HoopIQ** (identical scoring). **#22 Hard Mode** (no skips) ≈ **66.1 wins** (loses the
  full +2.6 re-spin value).
- **#24/#25 Champion = naive pick + hoarded re-spin:** **~70.0 mean wins, P(82-0) ≈ 2.7%** (3.8× greedy),
  dead-stable across seeds. Levers stack additively (+1 naive, +2.9 re-spin = **+3.9 vs greedy**).

## 9. Quick reference card

```
teamOvr = round(100*( ΣP/133.4*.46 + ΣR/39.7*.25 + ΣA/29.3*.18
                    + adjS/6.1*.07 + adjB/3.2*.04 )*10)/10
adjS = 5*mean(spg>0)   adjB = 5*mean(bpg>0)
wins = round(82*min(teamOvr/110,1)^1.15)     # 82-0 needs OVR>=110
grades: 80 PERFECT / 72 HISTORIC / 62 DYNASTY / 57 CONTENDER / 50 PLAYOFF / 40 LOTTERY / 0 TANKING
modes:  Classic & HoopIQ -> identical scoring (HoopIQ just hides stats)
spin:   uniform over valid (team,decade) pairs; 1960s-2020s only
skips:  1 team + 1 decade per GAME; team-skip keeps decade, decade-skip keeps team; off in Hard Mode
rule:   position doesn't affect score, only feasibility (fill PG/SG/SF/PF/C); swaps are unlimited
```
