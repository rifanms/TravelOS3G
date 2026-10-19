"""Provider tautan penginapan resmi (Booking.com / Agoda / Traveloka / Tiket.com).

Konteks kejujuran
-----------------
Satu-satunya sumber harga hotel yang pernah dipakai Travel OS adalah API
Hotellook (Travelpayouts). API itu **ditutup permanen pada 20 Oktober 2025**
dan Travelpayouts menyatakan tidak ada API hotel penggantinya. Karena itu
Travel OS **tidak menampilkan harga hotel sama sekali** — provider ini hanya
menghasilkan tautan pencarian resmi (``confidence="link_only"``) tanpa klaim
harga, ketersediaan kamar, atau rating apa pun.
"""

from __future__ import annotations

from typing import List
from urllib.parse import quote_plus

from .base import CONFIDENCE_LINK_ONLY, KIND_HOTEL, Offer, TicketProvider

# Templat tautan pencarian resmi. Hanya berisi parameter yang diminta penyedia;
# Travel OS tidak mengirim klaim harga/ketersediaan.
HOTEL_SEARCH_LINKS = (
    (
        "Booking.com",
        "https://www.booking.com/searchresults.html?ss={dest}&checkin={checkin}&checkout={checkout}",
    ),
    (
        "Agoda",
        "https://www.agoda.com/search?city={dest}&checkIn={checkin}&checkOut={checkout}",
    ),
    (
        "Traveloka",
        "https://www.traveloka.com/id-id/hotel/search?spec={dest}",
    ),
    (
        "Tiket.com",
        "https://www.tiket.com/hotel/search?q={dest}",
    ),
)

HOTELLOOK_CLOSED_NOTE = (
    "Harga hotel tidak ditampilkan: API harga hotel (Hotellook) ditutup "
    "permanen pada 20 Oktober 2025 dan Travelpayouts tidak menyediakan API "
    "hotel pengganti. Periksa tarif resmi langsung di situs penyedia."
)


class DeepLinkHotelProvider(TicketProvider):
    """Hanya tautan pencarian; tidak pernah menghasilkan harga hotel."""

    name = "deep_link_hotel"
    kind = KIND_HOTEL
    confidence = CONFIDENCE_LINK_ONLY
    requires_credentials = False

    def is_configured(self) -> bool:
        return True

    async def search(self, **kwargs) -> List[Offer]:
        location = kwargs.get("location") or kwargs.get("destination") or ""
        if not location:
            return []

        checkin = (kwargs.get("checkin") or kwargs.get("date") or "")[:10]
        checkout = (kwargs.get("checkout") or "")[:10]
        dest = quote_plus(str(location))

        offers: List[Offer] = []
        for label, template in HOTEL_SEARCH_LINKS:
            url = template.format(dest=dest, checkin=checkin, checkout=checkout)
            offers.append(
                Offer(
                    provider=self.name,
                    kind=KIND_HOTEL,
                    title=f"Cari penginapan di {location} di {label}",
                    price=None,
                    currency="IDR",
                    confidence=CONFIDENCE_LINK_ONLY,
                    deep_link=url,
                    details={
                        "ota": label,
                        "destination": location,
                        "checkin": checkin or None,
                        "checkout": checkout or None,
                        "price": None,
                        "price_formatted": None,
                        "note": HOTELLOOK_CLOSED_NOTE,
                    },
                )
            )
        return offers
