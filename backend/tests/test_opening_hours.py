"""Pengujian parser ``opening_hours`` OpenStreetMap (subset konservatif).

Prinsip yang diuji:
- Sintaks nyata dari database Travel OS diparse dengan benar.
- Yang tidak bisa diparse dengan yakin mengembalikan ``None`` (jam buka tidak
  diketahui) — bukan tebakan.
- ``None`` tidak pernah diperlakukan sebagai "tutup".
"""

import pytest

from src.itinerary.hours import (
    is_open_at,
    is_open_during,
    parse_opening_hours,
)

# 0=Senin .. 6=Minggu
MON, TUE, WED, THU, FRI, SAT, SUN = range(7)


def _m(text: str) -> int:
    hh, mm = text.split(":")
    return int(hh) * 60 + int(mm)


# --------------------------------------------------------------------------
# Nilai yang harus diparse (dari data nyata)
# --------------------------------------------------------------------------


def test_24_7_selalu_buka():
    spec = parse_opening_hours("24/7")
    assert spec is not None and spec.always_open is True
    assert is_open_at(spec, SUN, _m("03:00")) is True
    assert is_open_during(spec, MON, 0, 1440) is True


@pytest.mark.parametrize(
    "value,weekday,minute,expected",
    [
        ("Mo-Fr 07:30-16:00", MON, _m("08:00"), True),
        ("Mo-Fr 07:30-16:00", FRI, _m("15:59"), True),
        ("Mo-Fr 07:30-16:00", FRI, _m("16:30"), False),
        ("Mo-Fr 07:30-16:00", SAT, _m("10:00"), False),  # hari tak disebut = tutup
        ("Mo-Su 09:00-17:00", SUN, _m("12:00"), True),
        ("Tu-Sa 11:00-17:00", MON, _m("12:00"), False),
        ("Tu-Sa 11:00-17:00", TUE, _m("12:00"), True),
        ("11:00-23:00", MON, _m("12:00"), True),  # tanpa hari = semua hari
        ("11:00-23:00", MON, _m("06:00"), False),
        ("17:00-24:00", MON, _m("18:00"), True),  # warung malam
        ("17:00-24:00", MON, _m("12:00"), False),  # tidak boleh dijadwalkan siang
        ("Tu-Fr 15:00-21:00; Sa-Su 12:00-21:00", SAT, _m("13:00"), True),
        ("Tu-Fr 15:00-21:00; Sa-Su 12:00-21:00", MON, _m("16:00"), False),
        ("Tu-Su 11:00-23:00; Mo off", MON, _m("12:00"), False),  # eksplisit off
        ("Tu-Su 11:00-23:00; Mo off", TUE, _m("12:00"), True),
        ("Mo-Su,PH 10:00-22:00", SUN, _m("11:00"), True),  # PH diabaikan
        ("PH,Mo-Su 10:00-22:00", SUN, _m("11:00"), True),
        ("Mo-Th, Sa 09:00-12:00, 14:00-16:30; Fr 09:00-11:30, 14:30-16:30", THU, _m("15:00"), True),
        ("Mo-Th, Sa 09:00-12:00, 14:00-16:30; Fr 09:00-11:30, 14:30-16:30", THU, _m("13:00"), False),
        ("Su-Fr 07:00-23:00; Sa 07:00-00:00", SUN, _m("10:00"), True),
        ("06:00-10:00", MON, _m("09:00"), True),
        ("06:00-10:00", MON, _m("12:00"), False),
    ],
)
def test_parse_dan_cek_jam(value, weekday, minute, expected):
    spec = parse_opening_hours(value)
    assert spec is not None, value
    assert is_open_at(spec, weekday, minute) is expected


def test_lewat_tengah_malam():
    spec = parse_opening_hours("21:00-03:00")
    assert spec is not None
    assert is_open_at(spec, MON, _m("22:00")) is True
    assert is_open_at(spec, MON, _m("08:00")) is False
    # Sisa lewat tengah malam terbaca pada hari berikutnya.
    assert is_open_at(spec, TUE, _m("01:00")) is True
    assert is_open_at(spec, TUE, _m("04:00")) is False


def test_rentang_slot_memakai_tumpang_tindih():
    """Tempat buka 09:00 dianggap terbuka pada slot pagi 08:30-11:00."""
    spec = parse_opening_hours("Mo-Su 09:00-17:00")
    assert is_open_during(spec, MON, _m("08:30"), _m("11:00")) is True


def test_jendela_lintas_tengah_malam():
    """Slot larut malam 21:00-03:00 dinilai terhadap dua hari."""
    larut = parse_opening_hours("Mo-Su 21:00-03:00")
    assert is_open_during(larut, MON, _m("21:00"), _m("27:00")) is True
    assert is_open_during(larut, MON, _m("19:00"), _m("21:00")) is False
    # Tempat yang baru buka pukul 01:00 (dini hari) tetap tertangkap.
    dini = parse_opening_hours("Mo-Su 01:00-05:00")
    assert is_open_during(dini, MON, _m("21:00"), _m("27:00")) is True
    # Tempat siang tidak ikut tertangkap slot larut malam.
    siang = parse_opening_hours("Mo-Su 09:00-17:00")
    assert is_open_during(siang, MON, _m("21:00"), _m("27:00")) is False


def test_jendela_siang_tidak_menilai_hari_berikutnya():
    """Tanpa melewati tengah malam, hari berikutnya tidak boleh diikutkan."""
    pagi_besok = parse_opening_hours("Tu 08:00-10:00")
    # Slot pagi SENIN (08:30-11:00) tidak boleh cocok dengan jam Selasa.
    assert is_open_during(pagi_besok, MON, _m("08:30"), _m("11:00")) is False


# --------------------------------------------------------------------------
# Nilai yang HARUS dikembalikan None (tidak boleh menebak)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "   ",
        "Su 08:30",  # malformed (tak ada rentang)
        "Mon-Sat: 10 AM - 10 PM, Sun & Holiday: 08 AM - 10 PM",  # non-standar
        "sunrise-sunset",
        "Mo-Fr 09:00",  # hanya satu jam
        "kadang-kadang",
    ],
)
def test_tidak_yakin_mengembalikan_none(value):
    assert parse_opening_hours(value) is None


def test_none_tidak_dianggap_tutup():
    spec = parse_opening_hours("bukan jam buka")
    assert spec is None
    assert is_open_at(spec, MON, _m("12:00")) is None
    assert is_open_during(spec, MON, 0, 1440) is None
