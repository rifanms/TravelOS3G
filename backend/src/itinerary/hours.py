"""Parser ``opening_hours`` OpenStreetMap (subset konservatif, tanpa dependensi).

Menangani sintaks yang benar-benar muncul di data nyata Travel OS: ``24/7``,
``Mo-Fr 07:30-16:00``, ``Tu-Fr 15:00-21:00; Sa-Su 12:00-21:00``,
``Mo-Th, Sa 09:00-12:00, 14:00-16:30; Fr 09:00-11:30, 14:30-16:30``,
``Tu-Su 11:00-23:00; Mo off``, ``21:00-03:00`` (lewat tengah malam),
``Mo-Su,PH 10:00-22:00``.

Prinsip: **konservatif**. Bila ada bagian yang tidak bisa diparse dengan yakin,
kembalikan ``None`` (= jam buka tidak diketahui). Pemanggil TIDAK boleh
menyimpulkan apa pun dari ``None`` — jangan menebak, jangan mengarang.

Semantik OSM: hari yang tidak disebut = tutup (mis. ``Mo-Fr ...`` berarti
Sabtu/Minggu tutup). ``PH`` (public holiday) diabaikan karena tidak ada
kalender hari libur Indonesia di sistem ini.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

_DAY_INDEX = {
    "mo": 0, "tu": 1, "we": 2, "th": 3, "fr": 4, "sa": 5, "su": 6,
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
}

_DAY_TOKEN = r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|Mo|Tu|We|Th|Fr|Sa|Su)"
_DAY_PART = rf"{_DAY_TOKEN}(?:\s*-\s*{_DAY_TOKEN})?"
_DAYS = rf"{_DAY_PART}(?:\s*,\s*{_DAY_PART})*"
_TIME = r"\d{1,2}:\d{2}"
_RANGE = rf"{_TIME}\s*-\s*{_TIME}"
_RANGES = rf"{_RANGE}(?:\s*,\s*{_RANGE})*"

_RULE_RE = re.compile(rf"^(?:(?P<days>{_DAYS})\s+)?(?P<times>{_RANGES})$")
_OFF_RE = re.compile(rf"^(?P<days>{_DAYS})\s+off$")
_RANGE_RE = re.compile(
    r"^(?P<h1>\d{1,2}):(?P<m1>\d{2})\s*-\s*(?P<h2>\d{1,2}):(?P<m2>\d{2})$"
)

_ALWAYS_OPEN_VALUES = ("24/7", "24/7 open", "24h", "00:00-24:00", "0:00-24:00")


@dataclass(frozen=True)
class OpeningHours:
    """Interval buka per hari (0=Senin..6=Minggu), dalam menit sejak 00:00.

    Interval yang lewat tengah malam disimpan dengan ``end > 1440``.
    """

    intervals: Dict[int, Tuple[Tuple[int, int], ...]]
    always_open: bool = False
    source: str = ""


def parse_opening_hours(value: Optional[str]) -> Optional[OpeningHours]:
    """Parse ``opening_hours``; kembalikan ``None`` bila tidak yakin."""
    if not value or not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None

    if raw.lower() in _ALWAYS_OPEN_VALUES:
        return OpeningHours(intervals={}, always_open=True, source=raw)

    # Buang penanda hari libur (``PH``) bersama koma di sekitarnya, TANPA
    # merusak koma pemisah rentang waktu (mis. "09:00-12:00, 14:00-16:30").
    cleaned = re.sub(r",\s*PH\b", "", raw, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bPH\s*,\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bPH\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^\s*,\s*", "", cleaned)
    cleaned = re.sub(r"\s*,\s*$", "", cleaned)

    intervals: Dict[int, List[Tuple[int, int]]] = {}
    for raw_rule in cleaned.split(";"):
        rule = raw_rule.strip()
        if not rule:
            continue

        off = _OFF_RE.match(rule)
        if off:
            for day in _expand_days(off.group("days")) or []:
                intervals.setdefault(day, [])
            continue

        match = _RULE_RE.match(rule)
        if not match:
            return None  # ada bagian tak dikenal -> jangan menebak
        days = _expand_days(match.group("days")) if match.group("days") else list(range(7))
        if not days:
            return None
        for rng in match.group("times").split(","):
            parsed = _parse_range(rng.strip())
            if parsed is None:
                return None
            start, end = parsed
            for day in days:
                intervals.setdefault(day, []).append((start, end))

    if not intervals:
        return None
    return OpeningHours(
        intervals={day: tuple(bounds) for day, bounds in intervals.items()},
        source=raw,
    )


def _expand_days(text: str) -> Optional[List[int]]:
    days: List[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_raw, _, end_raw = part.partition("-")
            start = _DAY_INDEX.get(start_raw.strip().lower())
            end = _DAY_INDEX.get(end_raw.strip().lower())
            if start is None or end is None:
                return None
            idx, guard = start, 0
            while True:
                days.append(idx)
                guard += 1
                if idx == end or guard > 7:
                    break
                idx = (idx + 1) % 7
        else:
            idx = _DAY_INDEX.get(part.lower())
            if idx is None:
                return None
            days.append(idx)
    return days or None


def _parse_range(text: str) -> Optional[Tuple[int, int]]:
    match = _RANGE_RE.match(text)
    if not match:
        return None
    h1, m1, h2, m2 = (
        int(match.group("h1")),
        int(match.group("m1")),
        int(match.group("h2")),
        int(match.group("m2")),
    )
    if h1 > 24 or h2 > 24 or m1 > 59 or m2 > 59:
        return None
    start, end = h1 * 60 + m1, h2 * 60 + m2
    if start == end:
        return None
    if end < start:
        end += 1440  # lewat tengah malam
    return start, end


def _blocks(
    spec: OpeningHours, weekday: int, window_end: int = 1440
) -> List[Tuple[int, int]]:
    """Interval buka pada ``weekday``, termasuk sisa lewat tengah malam.

    Bila ``window_end`` melewati 1440 (mis. slot larut malam 21:00-03:00),
    interval pada hari BERIKUTNYA ikut digeser ``+1440`` agar jendela yang
    melintasi tengah malam dinilai dengan benar.
    """
    blocks: List[Tuple[int, int]] = list(spec.intervals.get(weekday, ()))
    for start, end in spec.intervals.get((weekday - 1) % 7, ()):
        if end > 1440:
            blocks.append((start - 1440, end - 1440))
    if window_end > 1440:
        for start, end in spec.intervals.get((weekday + 1) % 7, ()):
            blocks.append((start + 1440, end + 1440))
    return blocks


def is_open_during(
    spec: Optional[OpeningHours], weekday: int, start_min: int, end_min: int
) -> Optional[bool]:
    """Apakah tempat buka pada suatu rentang waktu.

    ``True``/``False`` bila jam buka diketahui; ``None`` bila tidak diketahui.
    Jendela yang melewati tengah malam (mis. 21:00-03:00) juga menilai hari
    berikutnya.
    """
    if spec is None:
        return None
    if spec.always_open:
        return True
    if start_min == end_min:
        end_min = start_min + 1
    return any(
        block_start < end_min and start_min < block_end
        for block_start, block_end in _blocks(spec, weekday, end_min)
    )


def is_open_at(spec: Optional[OpeningHours], weekday: int, minute: int) -> Optional[bool]:
    """Apakah tempat buka tepat pada ``minute`` (lihat :func:`is_open_during`)."""
    return is_open_during(spec, weekday, minute, minute + 1)
