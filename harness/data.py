"""Player data loading + filtering (reference doc Sec.2). FIXED.

Replicates the data prep the real game applies, and builds the valid
``(team, decade)`` index used by the offer generator. **This index is the full
dataset and lives only inside the harness -- it is never handed to the policy**
(that is the structural no-cheat boundary; the policy only ever sees a
:class:`harness.view.PolicyView`).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Sequence

# The spinner's decade list. The data also contains "1950s", but it is never
# offered, so we drop it at load time.
VALID_DECADES: tuple[str, ...] = (
    "1960s",
    "1970s",
    "1980s",
    "1990s",
    "2000s",
    "2010s",
    "2020s",
)

POSITIONS: tuple[str, ...] = ("PG", "SG", "SF", "PF", "C")
_POSITION_SET = set(POSITIONS)


@dataclass(frozen=True)
class PlayerRecord:
    """An immutable, hashable player. ``spg``/``bpg`` already coerced (null -> 0)."""

    id: str
    player: str
    team: str
    era: str  # one of VALID_DECADES; doubles as the player's decade
    pos: str
    ppg: float
    rpg: float
    apg: float
    spg: float
    bpg: float
    positions: tuple[str, ...]

    @property
    def decade(self) -> str:
        return self.era


def _num(value) -> float | None:
    """Coerce to float; return None for null/NaN/non-numeric."""
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(f):
        return None
    return f


def _clean_positions(raw) -> tuple[str, ...]:
    """Filter a positions field of null/"nan"/unknown slots; uppercase + dedupe."""
    if raw is None:
        return ()
    if isinstance(raw, str):
        # tolerate comma/slash separated strings just in case
        parts = [raw]
        for sep in (",", "/", "-", "|"):
            if sep in raw:
                parts = raw.split(sep)
                break
    else:
        parts = list(raw)

    out: list[str] = []
    for p in parts:
        if p is None:
            continue
        s = str(p).strip().upper()
        if not s or s == "NAN":
            continue
        if s in _POSITION_SET and s not in out:
            out.append(s)
    return tuple(out)


def _extract_rows(raw) -> list[dict]:
    """Accept a flat array, or a localStorage-cache wrapper ({data|players|value})."""
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for key in ("data", "players", "value", "rows"):
            inner = raw.get(key)
            if isinstance(inner, list):
                return inner
            # localStorage caches sometimes JSON-encode the inner payload twice
            if isinstance(inner, str):
                try:
                    decoded = json.loads(inner)
                except json.JSONDecodeError:
                    continue
                return _extract_rows(decoded)
    raise ValueError(
        "Could not find a player array in players.json. Expected a list, or a "
        "dict with a 'data'/'players'/'value' list."
    )


def load_players(path: str) -> tuple[PlayerRecord, ...]:
    """Load + filter players.json into immutable records (Sec.2 data prep)."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)

    rows = _extract_rows(raw)
    out: list[PlayerRecord] = []
    seen_ids: set[str] = set()

    for r in rows:
        era = r.get("era")
        if era not in VALID_DECADES:  # drops 1950s and any stray decades
            continue

        positions = _clean_positions(r.get("positions"))
        if not positions:  # no valid slot -> dropped
            continue

        ppg = _num(r.get("ppg"))
        rpg = _num(r.get("rpg"))
        apg = _num(r.get("apg"))
        if ppg is None or rpg is None or apg is None:  # required stats must exist
            continue

        spg = _num(r.get("spg")) or 0.0  # null/NaN -> 0 (the "?? 0" semantics)
        bpg = _num(r.get("bpg")) or 0.0

        pid = r.get("id") or r.get("baseSlug")
        if not pid:
            pid = f"{r.get('player')}|{r.get('team')}|{era}"
        pid = str(pid)
        # ensure uniqueness so the policy can reference players by id
        if pid in seen_ids:
            pid = f"{pid}#{len(seen_ids)}"
        seen_ids.add(pid)

        out.append(
            PlayerRecord(
                id=pid,
                player=str(r.get("player", "")),
                team=str(r.get("team", "")),
                era=era,
                pos=str(r.get("pos", positions[0])),
                ppg=ppg,
                rpg=rpg,
                apg=apg,
                spg=spg,
                bpg=bpg,
                positions=positions,
            )
        )

    return tuple(out)


def build_valid_pairs(
    players: Sequence[PlayerRecord],
) -> dict[tuple[str, str], tuple[PlayerRecord, ...]]:
    """Group players by ``(team, decade)``. A pair is valid iff it is non-empty."""
    grouped: dict[tuple[str, str], list[PlayerRecord]] = {}
    for p in players:
        grouped.setdefault((p.team, p.decade), []).append(p)
    return {key: tuple(v) for key, v in grouped.items()}
