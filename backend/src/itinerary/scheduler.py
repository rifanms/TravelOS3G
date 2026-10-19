"""Penugasan slot waktu yang sadar jam buka OSM (Fase 3 lanjutan).

Slot baku di bawah adalah **asumsi waktu kunjungan**, bukan klaim jam buka
tempat. Jam buka asli tetap ditampilkan apa adanya dari OSM (atau kosong).

Aturan penting:
- Tempat yang JELAS TUTUP pada seluruh slot (mis. warung ``17:00-24:00``)
  TIDAK dijadwalkan di slot pagi/siang — ia dilewatkan.
- Jam buka tidak diketahui (``parse_opening_hours`` -> ``None``) dianggap boleh
  di slot mana saja, tetapi ditandai ``hours_known=False`` (tidak menebak).
- Slot larut malam (``21:00-03:00``) hanya diisi bila jam buka PASTI terbuka,
  atau jam buka tidak diketahui DAN tempatnya kuliner. Ini mencegah museum
  tanpa jam buka "dijadwalkan" pada pukul 21:00 berdasarkan tebakan.
- Tempat yang tak dapat slot karena jam buka dilaporkan di ``unplaced_places``;
  yang tak dapat slot karena kapasitas dihitung terpisah — tidak dicampur.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .hours import is_open_during, parse_opening_hours

# (label waktu, periode, menit mulai, menit selesai, daypart)
Slot = Tuple[str, str, int, int, str]

SLOTS: Tuple[Slot, ...] = (
    ("08:30 - 11:00", "Pagi Hari", 8 * 60 + 30, 11 * 60, "pagi"),
    ("12:00 - 14:00", "Siang Hari", 12 * 60, 14 * 60, "siang"),
    ("15:00 - 17:30", "Sore Hari", 15 * 60, 17 * 60 + 30, "sore"),
    ("19:00 - 21:00", "Malam Hari", 19 * 60, 21 * 60, "malam"),
    # Slot larut malam: menangkap tempat yang HANYA buka malam
    # (mis. ``21:00-03:00``) agar tidak lagi dilaporkan "tutup".
    ("21:00 - 03:00", "Malam Hari (larut)", 21 * 60, 27 * 60, "malam_larut"),
)

# Daypart khusus slot larut malam.
_LATE_DAYPART = "malam_larut"

_PREFERENCE: Dict[str, Tuple[str, ...]] = {
    "kuliner": ("siang", "malam", "malam_larut", "sore", "pagi"),
    "wisata": ("pagi", "sore", "siang", "malam", "malam_larut"),
}


def _category_key(place: Dict[str, Any]) -> str:
    label = str(place.get("category") or "").lower()
    return "kuliner" if label.startswith("kuliner") else "wisata"


def _key(place: Dict[str, Any]) -> str:
    return str(place.get("name") or "").strip().lower()


def _unplaced_info(place: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "name": place.get("name"),
        "category": place.get("category") or "Wisata",
        "opening_hours": place.get("opening_hours"),
    }


def _unplaced_reason(
    place: Dict[str, Any], start: date, days_count: int, capacity: Optional[int]
) -> str:
    """Alasan tempat tidak dijadwalkan (jujur, tidak menyamakan sebab).

    - ``jam_buka``: jelas TUTUP pada seluruh slot sepanjang perjalanan.
    - ``kapasitas``: bisa dijadwalkan, tetapi slot sudah penuh.
    """
    spec = parse_opening_hours(place.get("opening_hours"))
    slots = _slots(capacity)
    for offset in range(max(1, days_count)):
        weekday = (start + timedelta(days=offset)).weekday()
        for _, _, start_min, end_min, _ in slots:
            if is_open_during(spec, weekday, start_min, end_min) is not False:
                return "kapasitas"
    return "jam_buka"


def _slots(capacity: Optional[int]) -> Tuple[Slot, ...]:
    return SLOTS[: capacity if capacity is not None else len(SLOTS)]


def assign_day(
    places: Sequence[Dict[str, Any]], day: date, capacity: Optional[int] = None
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Isi slot hari ini dari ``places``. Kembalikan ``(terjadwal, sisa)``.

    Tempat yang jelas tutup pada semua slot hari ini dibiarkan di ``sisa``
    (bukan dipaksakan) agar tidak ada "warung malam dijadwalkan siang".
    Slot larut malam hanya diisi bila jam buka PASTI terbuka, atau jam buka
    tidak diketahui DAN tempatnya kuliner (warung/angkringan larut malam
    lazim) — agar tidak menaruh museum tanpa jam buka pada pukul 21:00.
    """
    slots = _slots(capacity)
    early_slots = slots[:-1]
    available = list(places)
    scheduled: List[Dict[str, Any]] = []
    weekday = day.weekday()
    order = {_key(place): idx for idx, place in enumerate(available)}

    for label, period, start_min, end_min, daypart in slots:
        is_late = daypart == _LATE_DAYPART
        best: Any = None
        for place in available:
            spec = parse_opening_hours(place.get("opening_hours"))
            opened = is_open_during(spec, weekday, start_min, end_min)
            if opened is False:
                continue  # jelas tutup -> jangan dijadwalkan
            if is_late and opened is None and _category_key(place) != "kuliner":
                # Jam buka tidak diketahui & bukan kuliner: jangan menebak
                # bahwa ia buka lewat tengah malam.
                continue
            # Slot larut malam diutamakan untuk tempat yang HANYA bisa larut
            # (mis. ``21:00-03:00``) agar ia tidak kalah dari tempat yang bisa
            # dijadwalkan lebih awal.
            only_late = False
            if is_late:
                only_late = all(
                    is_open_during(spec, weekday, s, e) is False
                    for _, _, s, e, _ in early_slots
                )
            preference = _PREFERENCE.get(_category_key(place), ())
            preference_rank = (
                preference.index(daypart) if daypart in preference else len(preference)
            )
            score = (
                0 if only_late else 1,
                0 if opened else 1,
                preference_rank,
                order.get(_key(place), 999),
            )
            if best is None or score < best[0]:
                best = (score, place, bool(opened))

        if best is None:
            continue  # tak ada tempat layak -> slot dibiarkan kosong (jujur)

        _, chosen, known_open = best
        available.remove(chosen)
        scheduled.append(
            {
                "time": label,
                "period": period,
                "place": chosen,
                "open_at_scheduled_time": True if known_open else None,
                "hours_known": parse_opening_hours(chosen.get("opening_hours")) is not None,
            }
        )

    return scheduled, available


def build_trip_from_pool(
    ordered_pool: Sequence[Dict[str, Any]],
    start: date,
    days_count: int,
    capacity: Optional[int] = None,
) -> Tuple[List[List[Dict[str, Any]]], Dict[str, Any]]:
    """Template: distribusikan kumpulan tempat berurutan ke hari-hari."""
    available = list(ordered_pool)
    days: List[List[Dict[str, Any]]] = []
    for offset in range(max(1, days_count)):
        scheduled, available = assign_day(
            available, start + timedelta(days=offset), capacity
        )
        days.append(scheduled)
    return days, _stats(days, available, start, days_count, capacity)


def build_trip_from_days(
    day_lists: Sequence[Sequence[Dict[str, Any]]],
    start: date,
    capacity: Optional[int] = None,
) -> Tuple[List[List[Dict[str, Any]]], Dict[str, Any]]:
    """Jalur AI: hormati pilihan model, tetapi waktu disesuaikan jam buka."""
    days: List[List[Dict[str, Any]]] = []
    carry: List[Dict[str, Any]] = []
    for offset, chosen_list in enumerate(day_lists):
        pool = list(chosen_list) + carry
        scheduled, carry = assign_day(pool, start + timedelta(days=offset), capacity)
        days.append(scheduled)
    return days, _stats(days, carry, start, max(1, len(day_lists)), capacity)


def _stats(
    days: List[List[Dict[str, Any]]],
    leftover: List[Dict[str, Any]],
    start: date,
    days_count: int,
    capacity: Optional[int],
) -> Dict[str, Any]:
    """Statistik jujur: pisahkan "tutup" dari "slot penuh"."""
    closed: List[Dict[str, Any]] = []
    capacity_only = 0
    for place in leftover:
        reason = _unplaced_reason(place, start, days_count, capacity)
        if reason == "jam_buka":
            closed.append({**_unplaced_info(place), "reason": reason})
        else:
            capacity_only += 1
    return {
        "scheduled": sum(len(day) for day in days),
        "unplaced": len(leftover),
        "unplaced_closed": len(closed),
        "unplaced_capacity": capacity_only,
        # HANYA tempat yang benar-benar dilewatkan karena jam buka.
        "unplaced_places": closed,
        "hours_aware": True,
    }
