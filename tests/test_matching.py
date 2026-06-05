"""Feasibility / bipartite-matching tests (reference Sec.3.3-3.4)."""

from conftest import mk

from harness.matching import can_complete_lineup, is_valid_final


def test_perfect_matching_distinct_singletons():
    roster = [
        mk("a", 1, 1, 1, positions=("PG",)),
        mk("b", 1, 1, 1, positions=("SG",)),
        mk("c", 1, 1, 1, positions=("SF",)),
        mk("d", 1, 1, 1, positions=("PF",)),
        mk("e", 1, 1, 1, positions=("C",)),
    ]
    assert is_valid_final(roster)


def test_five_same_position_is_invalid():
    roster = [mk(i, 1, 1, 1, positions=("PG",)) for i in range(5)]
    assert not is_valid_final(roster)


def test_can_complete_lineup_gate():
    pg_only = mk("pg", 1, 1, 1, positions=("PG",))
    sg_only = mk("sg", 1, 1, 1, positions=("SG",))
    # Two PG-only players cannot both be placed.
    assert not can_complete_lineup([pg_only], candidate=mk("pg2", 1, 1, 1, positions=("PG",)))
    # PG + SG is fine.
    assert can_complete_lineup([pg_only], candidate=sg_only)


def test_forced_completion_with_scarce_slot():
    # Four single-position players leaving only C open; a C-eligible candidate
    # must complete the lineup.
    roster = [
        mk("a", 1, 1, 1, positions=("PG",)),
        mk("b", 1, 1, 1, positions=("SG",)),
        mk("c", 1, 1, 1, positions=("SF",)),
        mk("d", 1, 1, 1, positions=("PF",)),
    ]
    center = mk("e", 1, 1, 1, positions=("C",))
    assert can_complete_lineup(roster, candidate=center)
    assert is_valid_final(roster + [center])


def test_versatile_players_always_feasible():
    roster = [mk(i, 1, 1, 1, positions=("PG", "SG", "SF", "PF", "C")) for i in range(5)]
    assert is_valid_final(roster)
