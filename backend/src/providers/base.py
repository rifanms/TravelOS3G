"""Kontrak dasar provider tiket eksternal (Fase 1).

Prinsip utama modul ini: **tidak ada data karangan**. Setiap penawaran
membawa label kepercayaan (``confidence``) yang jujur:

- ``live``       : harga & ketersediaan real-time dari provider.
- ``indicative`` : harga indikatif (data agregat/cache provider), bukan
  ketersediaan live. Contoh: Travelpayouts.
- ``link_only``  : hanya tautan pencarian ke OTA, TANPA klaim harga.
  Contoh: kereta Indonesia (tidak ada API publik KAI).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

CONFIDENCE_LIVE = "live"
CONFIDENCE_INDICATIVE = "indicative"
CONFIDENCE_LINK_ONLY = "link_only"

KIND_FLIGHT = "flight"
KIND_TRAIN = "train"
KIND_HOTEL = "hotel"

KIND_TO_TRANSPORT_CATEGORY = {
    KIND_FLIGHT: "pesawat",
    KIND_TRAIN: "kereta",
}


class ProviderError(RuntimeError):
    """Kesalahan provider yang boleh ditampilkan sebagai status (bukan crash)."""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def format_idr(value: float) -> str:
    return "Rp " + f"{round(value):,}".replace(",", ".")


@dataclass
class Offer:
    """Satu penawaran dari provider eksternal."""

    provider: str
    kind: str
    title: str
    price: Optional[float] = None
    currency: str = "IDR"
    confidence: str = CONFIDENCE_INDICATIVE
    deep_link: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    is_simulated: bool = False
    source_verified: bool = True
    fetched_at: str = field(default_factory=utc_now_iso)

    @property
    def has_price(self) -> bool:
        return self.price is not None

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "provider": self.provider,
            "confidence": self.confidence,
            "currency": self.currency,
            "booking_url": self.deep_link,
            "data_source": f"provider:{self.provider}",
            "is_simulated": self.is_simulated,
            "source_verified": self.source_verified,
            "fetched_at": self.fetched_at,
        }
        if self.kind in KIND_TO_TRANSPORT_CATEGORY:
            data["transport_category"] = KIND_TO_TRANSPORT_CATEGORY[self.kind]
        data.update(self.details)
        return data


@dataclass
class ProviderStatus:
    """Status satu provider pada satu pencarian (untuk transparansi ke UI)."""

    name: str
    kind: str
    configured: bool
    ok: bool = False
    latency_ms: Optional[int] = None
    offer_count: int = 0
    error: Optional[str] = None
    note: str = ""
    # Observability (Fase 4): jumlah percobaan, status circuit breaker, dan
    # timeout yang benar-benar dipakai untuk provider ini.
    attempts: int = 1
    breaker_state: Optional[str] = None
    skipped: bool = False
    timeout_seconds: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "configured": self.configured,
            "ok": self.ok,
            "latency_ms": self.latency_ms,
            "offer_count": self.offer_count,
            "error": self.error,
            "note": self.note,
            "attempts": self.attempts,
            "breaker_state": self.breaker_state,
            "skipped": self.skipped,
            "timeout_seconds": self.timeout_seconds,
        }


class TicketProvider(ABC):
    """Kontrak provider tiket."""

    name: str = "provider"
    kind: str = KIND_FLIGHT
    confidence: str = CONFIDENCE_INDICATIVE
    requires_credentials: bool = True

    def __init__(self, config: Any = None):
        self.config = config

    def is_configured(self) -> bool:
        """True bila kredensial/parameter provider sudah tersedia."""
        return True

    @abstractmethod
    async def search(self, **kwargs) -> List[Offer]:
        """Kembalikan daftar :class:`Offer`. Wajib mengembalikan ``[]`` bila
        tidak ada hasil — JANGAN mengarang data."""
        raise NotImplementedError

    def health(self) -> ProviderStatus:
        configured = self.is_configured()
        note = ""
        if not configured:
            note = "Kredensial belum diisi; provider tidak aktif."
        return ProviderStatus(
            name=self.name,
            kind=self.kind,
            configured=configured,
            ok=configured,
            note=note,
        )
