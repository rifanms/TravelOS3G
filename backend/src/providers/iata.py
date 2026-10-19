"""Peta nama kota Indonesia -> kode IATA.

Dipakai provider penerbangan (Travelpayouts memerlukan kode IATA, bukan nama
kota). Bila kota tidak dikenali, provider mengembalikan status error yang
jujur alih-alih menebak bandara.
"""

from __future__ import annotations

from typing import Optional

CITY_TO_IATA = {
    "jakarta": "CGK",
    "bali": "DPS",
    "denpasar": "DPS",
    "yogyakarta": "YIA",
    "jogja": "YIA",
    "jogjakarta": "YIA",
    "yogya": "YIA",
    "surabaya": "SUB",
    "medan": "KNO",
    "makassar": "UPG",
    "semarang": "SRG",
    "solo": "SOC",
    "surakarta": "SOC",
    "lombok": "LOP",
    "padang": "PDG",
    "palembang": "PLM",
    "balikpapan": "BPN",
    "labuan bajo": "LBJ",
    "labuanbajo": "LBJ",
    "malang": "MLG",
    "bandung": "BDO",
    "batam": "BTH",
    "manado": "MDC",
    "pontianak": "PNK",
    "banjarmasin": "BDJ",
    "pekanbaru": "PKU",
    "jayapura": "DJJ",
    "ambon": "AMQ",
    "kupang": "KOE",
    "ternate": "TTE",
    "samarinda": "AAP",
    "jambi": "DJB",
    "bengkulu": "BKS",
    "lampung": "TKG",
    "banda aceh": "BTJ",
    "gorontalo": "GTO",
    "kendari": "KDI",
    "palu": "PLW",
    "palangkaraya": "PKY",
    "tanjung pandan": "TJQ",
    "belitung": "TJQ",
    "sorong": "SOQ",
    "timika": "TIM",
    "merauke": "MKQ",
    "banyuwangi": "BWX",
    "cilacap": "CXP",
    "pangkal pinang": "PGK",
    "tarakan": "TRK",
    "banda lampung": "TKG",
}

# Nama alternatif yang umum dipakai pengguna.
_ALIASES = {
    "jogjakarta": "yogyakarta",
    "jogja": "yogyakarta",
    "yogya": "yogyakarta",
    "denpasar": "bali",
    "surakarta": "solo",
}


def resolve_iata(city: str) -> Optional[str]:
    """Kembalikan kode IATA untuk sebuah nama kota, atau ``None`` bila tidak ada."""
    if not city:
        return None
    key = city.strip().lower()
    if key in CITY_TO_IATA:
        return CITY_TO_IATA[key]
    if key in _ALIASES:
        return CITY_TO_IATA.get(_ALIASES[key])

    # Cocokkan substring (mis. "Kota Yogyakarta" -> "yogyakarta").
    for name, code in CITY_TO_IATA.items():
        if name in key:
            return code
    return None
