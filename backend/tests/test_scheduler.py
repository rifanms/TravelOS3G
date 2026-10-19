"""Pengujian penjadwalan sadar jam buka (``src.itinerary.scheduler``).

Fokus: tempat yang JELAS TUTUP tidak pernah dijadwalkan di slot yang salah
(mis. warung malam dijadwalkan siang), tempat tanpa jam buka tetap dijadwalkan
dengan tanda jujur, dan tempat yang tak dapat slot tidak dibuang diam-diam.
"""

from datetime import date

from src.itinerary.scheduler import (
    SLOTS,
    assign_day,
    build_trip_from_days,
    build_trip_from_pool,
)

# 2026-11-02 adalah hari Senin.
MONDAY = date(2026, 11, 2)
SUNDAY = date(2026, 11, 1)


def place(name, category="Wisata", hours=None):
    return {"name": name, "category": category, "opening_hours": hours}


# --------------------------------------------------------------------------
# assign_day
# --------------------------------------------------------------------------


def test_warung_malam_tidak_dijadwalkan_siang():
    warung = place("Bakmi Jawa Sunar", "Kuliner", "17:00-24:00")
    scheduled, remaining = assign_day([warung], MONDAY)

    assert len(scheduled) == 1
    assert scheduled[0]["place"]["name"] == "Bakmi Jawa Sunar"
    assert scheduled[0]["period"] in ("Sore Hari", "Malam Hari")
    assert scheduled[0]["open_at_scheduled_time"] is True
    assert scheduled[0]["hours_known"] is True


def test_jam_buka_tidak_diketahui_tetap_dijadwalkan_dengan_jujur():
    misteri = place("Tempat Misteri", "Wisata", None)
    scheduled, _ = assign_day([misteri], MONDAY)

    assert len(scheduled) == 1
    assert scheduled[0]["hours_known"] is False
    assert scheduled[0]["open_at_scheduled_time"] is None


def test_24_7_bisa_di_slot_pagi():
    toko = place("Indomaret", "Kuliner", "24/7")
    scheduled, _ = assign_day([toko], MONDAY)
    assert scheduled[0]["period"] == "Pagi Hari"
    assert scheduled[0]["open_at_scheduled_time"] is True


def test_kapasitas_lima_slot_bila_semua_layak():
    # Kuliner 24/7 layak di semua slot (termasuk larut malam).
    places = [place(f"Warung {i}", "Kuliner", "24/7") for i in range(8)]
    scheduled, remaining = assign_day(places, MONDAY)
    assert len(scheduled) == 5
    assert len(remaining) == 3


def test_wisata_tanpa_jam_buka_tidak_masuk_slot_larut():
    """Museum tanpa jam buka hanya memakai 4 slot siang (bukan slot 21:00)."""
    places = [place(f"Wisata {i}", "Wisata", None) for i in range(8)]
    scheduled, remaining = assign_day(places, MONDAY)

    assert len(scheduled) == 4
    assert "Malam Hari (larut)" not in [item["period"] for item in scheduled]
    assert len(remaining) == 4


def test_wisata_dengan_jam_jelas_boleh_masuk_slot_larut():
    """Yang dilarang menebak, bukan kategorinya: jam jelas boleh slot larut."""
    pasar = place("Pasar Malam Sekaten", "Wisata", "Mo-Su 18:00-23:00")
    scheduled, _ = assign_day([pasar], MONDAY)
    assert scheduled[0]["period"] == "Malam Hari"
    # Slot malam (19:00-21:00) lebih dulu; pastikan ia tidak ditolak karena kategori.
    assert scheduled[0]["open_at_scheduled_time"] is True


def test_slot_dibiarkan_kosong_bila_semua_tutup():
    # Hanya buka 04:00-08:00 → tidak bertumpang tindih dengan slot mana pun
    # (slot terakhir 21:00-03:00 tidak menyentuh dini hari 04:00).
    toko = place("Toko Subuh", "Wisata", "04:00-08:00")
    scheduled, remaining = assign_day([toko], MONDAY)
    assert scheduled == []
    assert remaining == [toko]


# --------------------------------------------------------------------------
# Slot larut malam (21:00-03:00)
# --------------------------------------------------------------------------


def test_tempat_larut_malam_dapat_slot_bukan_dilaporkan_tutup():
    """Warung ``21:00-03:00`` dulu masuk ``unplaced_closed``; sekarang dapat slot."""
    lesehan = place("Gudeg Mbak Sasha (Lesehan)", "Kuliner", "21:00-03:00")
    scheduled, remaining = assign_day([lesehan], MONDAY)

    assert len(scheduled) == 1
    assert scheduled[0]["period"] == "Malam Hari (larut)"
    assert scheduled[0]["time"] == "21:00 - 03:00"
    assert scheduled[0]["open_at_scheduled_time"] is True
    assert scheduled[0]["hours_known"] is True
    assert remaining == []


def test_larut_malam_tidak_dipakai_untuk_menebak_bukan_kuliner():
    """Museum tanpa jam buka TIDAK ditaruh pada slot 21:00 (tidak mengarang)."""
    penuh = [place(f"Warung {i}", "Kuliner", "24/7") for i in range(4)]
    museum = place("Museum Misteri", "Wisata", None)

    scheduled, remaining = assign_day(penuh + [museum], MONDAY)
    periods = [item["period"] for item in scheduled]

    assert "Malam Hari (larut)" not in periods
    assert museum in remaining


def test_larut_malam_boleh_untuk_kuliner_tanpa_jam_buka():
    penuh = [place(f"Warung {i}", "Kuliner", "24/7") for i in range(4)]
    angkringan = place("Angkringan Lik Min", "Kuliner", None)

    scheduled, remaining = assign_day(penuh + [angkringan], MONDAY)
    larut = next(item for item in scheduled if item["period"] == "Malam Hari (larut)")

    assert larut["place"]["name"] == "Angkringan Lik Min"
    assert larut["open_at_scheduled_time"] is None
    assert remaining == []


def test_slot_larut_diutamakan_untuk_yang_hanya_buka_larut():
    """Tempat 21:00-03:00 menang slot larut atas tempat yang bisa dijadwalkan siang."""
    pengisi = [place(f"Pengisi {i}", "Kuliner", "24/7") for i in range(4)]
    bisa_siang = place("Bakso Pak Narto", "Kuliner", "10:00-23:00")
    hanya_larut = place("Gudeg Mbak Sasha (Lesehan)", "Kuliner", "21:00-03:00")

    scheduled, _ = assign_day(pengisi + [bisa_siang, hanya_larut], MONDAY)
    larut = next(item for item in scheduled if item["period"] == "Malam Hari (larut)")

    assert larut["place"]["name"] == "Gudeg Mbak Sasha (Lesehan)"


def test_menghormati_hari_operasional():
    # Tutup setiap Senin.
    tempat = place("Museum Tutup Senin", "Wisata", "Tu-Su 09:00-17:00")
    scheduled_monday, remaining = assign_day([tempat], MONDAY)
    assert scheduled_monday == []
    scheduled_sunday, _ = assign_day([tempat], SUNDAY)
    assert len(scheduled_sunday) == 1


# --------------------------------------------------------------------------
# build_trip_from_pool (template)
# --------------------------------------------------------------------------


def test_distribusi_ke_beberapa_hari():
    pool = [place(f"T{i}", "Kuliner", "24/7") for i in range(6)]
    days, stats = build_trip_from_pool(pool, MONDAY, 2)

    assert [len(day) for day in days] == [5, 1]
    assert stats["scheduled"] == 6
    assert stats["unplaced"] == 0
    assert stats["hours_aware"] is True


def test_tempat_tak_dapat_slot_dilaporkan():
    toko = place("Toko Subuh", "Wisata", "04:00-08:00")
    days, stats = build_trip_from_pool([toko], MONDAY, 1)

    assert days == [[]]
    assert stats["unplaced"] == 1
    assert stats["unplaced_closed"] == 1
    assert stats["unplaced_places"][0]["name"] == "Toko Subuh"
    assert stats["unplaced_places"][0]["reason"] == "jam_buka"


def test_slot_penuh_dibedakan_dari_tutup():
    """Tempat 24/7 yang tak dapat slot = KAPASITAS, bukan "tutup"."""
    pool = [place(f"Toko {i}", "Kuliner", "24/7") for i in range(6)]
    _, stats = build_trip_from_pool(pool, MONDAY, 1)

    assert stats["unplaced_capacity"] == 1
    assert stats["unplaced_closed"] == 0
    assert stats["unplaced_places"] == []


def test_tanpa_jam_buka_tidak_pernah_dianggap_tutup():
    # Wisata tanpa jam buka: 4 slot siang; slot larut menolak menebak.
    pool = [place(f"Tempat {i}", "Wisata", None) for i in range(6)]
    _, stats = build_trip_from_pool(pool, MONDAY, 1)

    assert stats["unplaced_closed"] == 0
    assert stats["unplaced_places"] == []
    assert stats["unplaced_capacity"] == 2


# --------------------------------------------------------------------------
# build_trip_from_days (jalur AI)
# --------------------------------------------------------------------------


def test_jalur_ai_waktu_disesuaikan_jam_buka():
    warung = place("Warung Malam", "Kuliner", "17:00-24:00")
    candi = place("Candi", "Wisata", "08:00-17:00")

    days, stats = build_trip_from_days([[warung, candi]], MONDAY)
    assert stats["scheduled"] == 2

    periods = {item["period"]: item["place"]["name"] for item in days[0]}
    assert periods.get("Pagi Hari") == "Candi"
    assert "Warung Malam" not in (periods.get("Pagi Hari"), periods.get("Siang Hari"))
    assert periods.get("Sore Hari") == "Warung Malam"


def test_slot_baku_lima_termasuk_larut_malam():
    assert len(SLOTS) == 5
    assert [slot[1] for slot in SLOTS] == [
        "Pagi Hari",
        "Siang Hari",
        "Sore Hari",
        "Malam Hari",
        "Malam Hari (larut)",
    ]
    assert SLOTS[-1][2] == 21 * 60 and SLOTS[-1][3] == 27 * 60
