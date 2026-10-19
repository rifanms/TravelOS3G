"""Provider tautan kereta Indonesia (KAI Access / Tiket.com / Traveloka).

Tidak ada API publik untuk jadwal & harga kereta Indonesia. Karena itu
provider ini HANYA menghasilkan tautan pencarian resmi
(``confidence="link_only"``) dan **tidak mengklaim harga, jadwal, atau
ketersediaan kursi apa pun**.
"""

from __future__ import annotations

from typing import Any, List

from .base import CONFIDENCE_LINK_ONLY, KIND_TRAIN, Offer, TicketProvider

OTA_SEARCH_LINKS = (
    ("KAI Access", "https://booking.kai.id/"),
    ("Tiket.com", "https://www.tiket.com/kereta-api"),
    ("Traveloka", "https://www.traveloka.com/id-id/kereta-api"),
)

LINK_ONLY_NOTE = (
    "Travel OS tidak menampilkan harga/jadwal kereta karena tidak ada API "
    "publik KAI. Periksa jadwal dan harga terkini di situs resmi."
)


class DeepLinkTrainProvider(TicketProvider):
    name = "deep_link_train"
    kind = KIND_TRAIN
    confidence = CONFIDENCE_LINK_ONLY
    requires_credentials = False

    def is_configured(self) -> bool:
        return True

    async def search(self, **kwargs) -> List[Offer]:
        origin = kwargs.get("origin") or ""
        destination = kwargs.get("destination") or ""
        date = kwargs.get("date") or ""
        transport_type = kwargs.get("transport_type", "all")

        if transport_type not in ("all", "train", None, ""):
            return []

        offers: List[Offer] = []
        for label, url in OTA_SEARCH_LINKS:
            offers.append(
                Offer(
                    provider=self.name,
                    kind=KIND_TRAIN,
                    title=f"Cari kereta {origin} → {destination} di {label}",
                    price=None,
                    currency="IDR",
                    confidence=CONFIDENCE_LINK_ONLY,
                    deep_link=url,
                    details={
                        "ota": label,
                        "origin": origin,
                        "destination": destination,
                        "date": date,
                        "price": None,
                        "price_formatted": None,
                        "note": LINK_ONLY_NOTE,
                    },
                )
            )
        return offers
