"""Scorer unit tests -- the trickiest spec details: rounding + the spg/bpg coupling."""

from conftest import mk

from harness.scoring import (
    adj_defensive,
    grade_from_wins,
    js_round,
    team_ovr,
    wins_from_ovr,
)


def test_js_round_is_half_up():
    # Python's round() would give 2 for 2.5 (banker's); JS Math.round gives 3.
    assert js_round(0.5) == 1
    assert js_round(1.5) == 2
    assert js_round(2.5) == 3
    assert js_round(-0.5) == 0  # floor(-0.5 + 0.5) = floor(0.0) = 0


def test_adj_defensive_projects_across_five():
    # One defender with spg>0 + four zeros => 5 * mean(nonzero) = 5 * that value.
    assert adj_defensive([0, 0, 0, 0, 2.0]) == 10.0
    # All-zero lineup => defensive term is exactly 0 (the 5/count guard).
    assert adj_defensive([0, 0, 0, 0, 0]) == 0.0
    # 5 * mean of the nonzero values only.
    assert adj_defensive([1.0, 1.0]) == 5.0
    assert adj_defensive([2.0, 0.0, 0.0]) == 10.0


def test_team_ovr_exact_no_defense():
    # Five identical 20/10/5 players, no steals/blocks.
    roster = [mk(i, 20.0, 10.0, 5.0) for i in range(5)]
    # raw = 100/133.4*.46 + 50/39.7*.25 + 25/29.3*.18 -> *1000 -> 813.27 -> 813 -> 81.3
    assert team_ovr(roster) == 81.3
    assert wins_from_ovr(81.3) == 58
    assert grade_from_wins(58) == ("B", "CONTENDER")


def test_perfect_and_cap():
    assert wins_from_ovr(110.0) == 82  # perfect season
    assert wins_from_ovr(100.0) < 82  # clearly short of 82-0
    assert wins_from_ovr(140.0) == 82  # capped by min(ovr/110, 1)


def test_a_little_defense_can_be_worse_than_none():
    # Reference Sec.6.4: against a roster whose nonzero blocks average 1.0, a 5th
    # player with 0.0 blocks (excluded) ties the average, but 0.2 blocks drags it
    # down. So 0.0 >= 1.0 > 0.2 in resulting team OVR.
    base = [mk(i, 20.0, 10.0, 5.0, bpg=1.0) for i in range(4)]

    def with_fifth(bpg):
        return team_ovr(base + [mk("x", 20.0, 10.0, 5.0, bpg=bpg)])

    ovr_zero = with_fifth(0.0)
    ovr_low = with_fifth(0.2)
    ovr_match = with_fifth(1.0)

    assert ovr_zero == ovr_match  # 0.0 excluded -> mean stays 1.0, same as 1.0
    assert ovr_zero > ovr_low  # 0.2 pulls the mean below 1.0
