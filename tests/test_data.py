"""Data loading + filtering tests (reference Sec.2 data prep)."""

import json

from harness.data import build_valid_pairs, load_players


def _write(tmp_path, rows):
    path = tmp_path / "players.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return str(path)


def test_filters_and_coercions(tmp_path):
    rows = [
        # kept, normal
        {"id": "1", "player": "A", "team": "BOS", "era": "1990s", "pos": "PG",
         "ppg": 25, "rpg": 5, "apg": 7, "spg": 1.5, "bpg": 0.3, "positions": ["PG", "SG"]},
        # dropped: 1950s never offered
        {"id": "2", "player": "B", "team": "BOS", "era": "1950s", "pos": "C",
         "ppg": 20, "rpg": 18, "apg": 3, "spg": None, "bpg": None, "positions": ["C"]},
        # dropped: no valid position
        {"id": "3", "player": "C", "team": "LAL", "era": "2000s", "pos": "nan",
         "ppg": 20, "rpg": 8, "apg": 5, "spg": 1.0, "bpg": 1.0, "positions": ["nan"]},
        # kept, null spg/bpg coerced to 0.0
        {"id": "4", "player": "D", "team": "LAL", "era": "1970s", "pos": "SF",
         "ppg": 30, "rpg": 6, "apg": 4, "spg": None, "bpg": None, "positions": ["SF"]},
        # dropped: required stat is null
        {"id": "5", "player": "E", "team": "NYK", "era": "2010s", "pos": "PF",
         "ppg": None, "rpg": 7, "apg": 2, "spg": 1.0, "bpg": 1.0, "positions": ["PF"]},
    ]
    players = load_players(_write(tmp_path, rows))
    by_id = {p.id: p for p in players}

    assert set(by_id) == {"1", "4"}
    assert by_id["4"].spg == 0.0 and by_id["4"].bpg == 0.0  # null -> 0
    assert by_id["1"].positions == ("PG", "SG")


def test_valid_pairs_grouping(tmp_path):
    rows = [
        {"id": "1", "player": "A", "team": "BOS", "era": "1990s", "pos": "PG",
         "ppg": 25, "rpg": 5, "apg": 7, "spg": 1.5, "bpg": 0.3, "positions": ["PG"]},
        {"id": "2", "player": "B", "team": "BOS", "era": "1990s", "pos": "C",
         "ppg": 20, "rpg": 18, "apg": 3, "spg": 1.0, "bpg": 2.0, "positions": ["C"]},
        {"id": "3", "player": "C", "team": "LAL", "era": "2000s", "pos": "SF",
         "ppg": 28, "rpg": 8, "apg": 5, "spg": 1.0, "bpg": 1.0, "positions": ["SF"]},
    ]
    players = load_players(_write(tmp_path, rows))
    pairs = build_valid_pairs(players)
    assert set(pairs) == {("BOS", "1990s"), ("LAL", "2000s")}
    assert len(pairs[("BOS", "1990s")]) == 2


def test_localstorage_cache_wrapper(tmp_path):
    rows = [{"id": "1", "player": "A", "team": "BOS", "era": "1990s", "pos": "PG",
             "ppg": 25, "rpg": 5, "apg": 7, "spg": 1.5, "bpg": 0.3, "positions": ["PG"]}]
    wrapped = {"version": "v2", "timestamp": 0, "data": rows}
    players = load_players(_write(tmp_path, wrapped))
    assert len(players) == 1
