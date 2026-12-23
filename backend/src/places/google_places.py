"""Enrichment opsional via Google Places API (New).

Hanya dipakai untuk **foto & rating** (OSM tidak punya keduanya). Aktif
hanya bila ``GOOGLE_PLACES_API_KEY`` diisi, dan jumlah panggilan dibatasi
``MAX_GOOGLE_CALLS_PER_SEARCH`` untuk melindungi kuota/biaya.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from ..http_client import AsyncHttpClient, HttpError
from ..providers.base import ProviderStatus

logger = logging.getLogger(__name__)

PROVIDER_NAME = "google_places"
SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = "places.id,places.displayName,places.rating,places.userRatingCount,places.photos"
# Kata umum yang tidak membedakan satu tempat dari tempat lain sekitarnya.
_GENERIC_WORDS = {
    "museum", "restoran", "restaurant", "warung", "kedai", "cafe", "kafe",
    "hotel", "rumah", "makan", "taman", "pura", "candi", "masjid", "gereja",
    "pasar", "kota", "jalan", "jl", "indonesia", "the", "and", "of", "di",
    "resort", "villa", "penginapan", "wisata", "tempat",
}
# Jenis tempat yang membedakan sebuah usaha dari institusi/objek lain bernama mirip.
_PLACE_KINDS = {
    "warung", "restoran", "restaurant", "kedai", "cafe", "kafe", "rumah",
    "makan", "hotel", "museum", "taman", "pura", "candi", "masjid", "gereja",
    "pasar", "resort", "villa", "penginapan",
}


class GooglePlacesClient:
    def __init__(self, config: Any, http: AsyncHttpClient, dal: Any = None):
        self.config = config
        self.http = http
        self.dal = dal
        self.quota_locked = False

    @property
    def enabled(self) -> bool:
        return bool(getattr(self.config, "google_places_api_key", ""))

    @staticmethod
    def _month_usage_key() -> str:
        return f"google_text_search:{datetime.now(timezone.utc).strftime('%Y-%m')}"

    @staticmethod
    def _is_same_place(query: str, candidate: Any) -> bool:
        """Apakah hasil Google memang tempat yang dicari (bukan sekadar nama mirip).

        Google Text Search bisa mengembalikan tempat lain yang hanya berbagi
        kata umum ("Museum Sumatera Utara" untuk "Museum Perjuangan Pers
        Sumatera Utara"). Nama kandidat harus memuat seluruh kata pembeda dari
        query (kata umum seperti "museum"/"restoran" diabaikan).
        """
        if not isinstance(candidate, dict):
            return False
        display = candidate.get("displayName")
        title = display.get("text") if isinstance(display, dict) else display
        if not isinstance(title, str) or not title.strip():
            # Tanpa nama, hanya boleh bila query satu-satunya hasil.
            return False

        def words(value: str) -> set[str]:
            text = unicodedata.normalize("NFKD", value.casefold())
            plain = "".join(c for c in text if not unicodedata.combining(c))
            return set(re.findall(r"[^\W_]+", plain))

        identity = words(query) - _GENERIC_WORDS
        if not identity:
            return True
        candidate = words(title)
        if not identity.issubset(candidate):
            return False
        # "Warung Cahaya Baru" tidak boleh cocok dengan "Cahaya Baru Institute":
        # bila query menyebut jenis tempat (warung/restoran/museum...), nama
        # kandidat juga harus menyebut hal serupa.
        kinds = words(query) & _PLACE_KINDS
        if kinds and not (kinds & candidate):
            return False
        return True

    async def search_place(
        self,
        query: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cari satu tempat; kembalikan dict enrichment (boleh kosong).

        ``query`` dipakai untuk pencarian teks, sedangkan ``name`` (bila ada)
        dipakai untuk memvalidasi bahwa hasilnya memang tempat yang sama.
        """
        if not self.enabled:
            return {}

        if self.dal is not None:
            limit = int(getattr(self.config, "google_monthly_text_search_limit", 950))
            allowed, used = self.dal.try_consume_api_quota(
                self._month_usage_key(), limit
            )
            if not allowed:
                self.quota_locked = True
                logger.warning(
                    "Google Places Text Search dikunci: kuota gratis bulanan tercapai (%d/%d).",
                    used,
                    limit,
                )
                return {}
            self.quota_locked = False

        body: Dict[str, Any] = {"textQuery": query, "languageCode": "id"}
        if lat is not None and lon is not None:
            body["locationBias"] = {
                "circle": {
                    "center": {"latitude": lat, "longitude": lon},
                    "radius": 2000.0,
                }
            }

        headers = {
            "X-Goog-Api-Key": self.config.google_places_api_key,
            "X-Goog-FieldMask": FIELD_MASK,
        }

        try:
            payload = await self.http.post_json(SEARCH_URL, json_body=body, headers=headers)
        except HttpError as exc:
            logger.warning("Google Places gagal: %s", exc)
            return {}

        places = payload.get("places") if isinstance(payload, dict) else None
        if not places:
            return {}

        # Ambil hasil pertama yang benar-benar tempat yang dicari; foto & rating
        # dari tempat lain tidak boleh menempel ke tempat ini.
        expected = name or query
        first = next((p for p in places if self._is_same_place(expected, p)), None)
        if first is None:
            logger.debug("Google Places: tidak ada hasil yang cocok untuk %r", query)
            return {}
        photo_url = self._photo_url(first)
        return {
            "rating": first.get("rating"),
            "rating_count": first.get("userRatingCount"),
            "photo_url": photo_url,
            "google_place_id": first.get("id"),
        }

    def _photo_url(self, place: Dict[str, Any]) -> Optional[str]:
        photos = place.get("photos")
        if not photos or not isinstance(photos, list):
            return None
        name = photos[0].get("name")
        if not name:
            return None
        key = self.config.google_places_api_key
        return (
            f"https://places.googleapis.com/v1/{name}/media"
            f"?maxWidthPx=800&key={key}"
        )

    def status(self, ok: bool, error: Optional[str] = None, note: str = "", count: int = 0) -> Dict[str, Any]:
        if self.quota_locked:
            ok = False
            error = error or "quota_exceeded"
            note = note or "Terkunci: batas kuota gratis bulanan Google Places tercapai (diblokir agar tetap Rp0)."
        return ProviderStatus(
            name=PROVIDER_NAME,
            kind="enrichment",
            configured=self.enabled,
            ok=ok,
            offer_count=count,
            error=error,
            note=note or ("Kunci API belum diisi." if not self.enabled else ""),
        ).to_dict()
