"""Registry provider tiket (Fase 1).

Provider yang tidak punya kredensial tetap terdaftar tetapi ditandai
``configured=False`` sehingga UI bisa menampilkan status jujur.
"""

from __future__ import annotations

from typing import List, Optional

from ..config import AppConfig, get_config
from .base import TicketProvider
from .deep_link import DeepLinkTrainProvider
from .deep_link_hotel import DeepLinkHotelProvider
from .travelpayouts_flights import TravelpayoutsFlightsProvider


def build_providers(config: Optional[AppConfig] = None) -> List[TicketProvider]:
    cfg = config or get_config()
    return [
        TravelpayoutsFlightsProvider(cfg.providers),
        # Harga hotel tidak lagi tersedia: API Hotellook ditutup permanen
        # (20 Okt 2025) tanpa pengganti. Provider ini hanya memberi tautan
        # pencarian resmi — tanpa harga karangan.
        DeepLinkHotelProvider(cfg.providers),
        DeepLinkTrainProvider(cfg.providers),
    ]


def providers_health(config: Optional[AppConfig] = None) -> List[dict]:
    """Status tiap provider tanpa memanggil jaringan (murah & aman kuota)."""
    return [provider.health().to_dict() for provider in build_providers(config)]
