"""Orkestrasi sumber tempat wisata & kuliner (Fase 2).

Alur: cache (TTL) -> geocode Nominatim -> Overpass per kategori -> enrichment
Google Places (opsional) -> simpan ke SQLite.

Prinsip: bila sumber eksternal gagal dan cache tidak ada, hasilnya KOSONG
dengan catatan jujur — Travel OS tidak mengarang tempat wisata/kuliner.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from ..config import get_config
from ..database.models import GeoCacheEntry
from ..http_client import AsyncHttpClient
from ..timeutil import expiry_iso, is_expired
from .geocoder import NominatimGeocoder
from .google_places import GooglePlacesClient
from .mapping import (
    CATEGORY_ATTRACTION,
    CATEGORY_CULINARY,
    CATEGORIES,
    element_to_place,
    normalize_destination,
    place_to_ui,
)
from .overpass import OverpassClient

logger = logging.getLogger(__name__)

DATA_SOURCE = "osm_overpass"

NO_DATA_NOTE = (
    "Tidak ada data tempat wisata/kuliner yang bisa diambil dari OpenStreetMap "
    "untuk destinasi ini. Travel OS tidak mengarang tempat."
)
STALE_NOTE = (
    "Sumber OpenStreetMap sedang tidak dapat dihubungi; menampilkan data cache lama."
)
CACHE_NOTE = "Data tempat dari cache lokal (sumber: OpenStreetMap)."
OSM_NOTE = "Data tempat baru diambil dari OpenStreetMap (Nominatim + Overpass)."
REFRESHING_NOTE = (
    "Data tempat wisata/kuliner sedang diambil dari OpenStreetMap di latar "
    "belakang (server publik Overpass bisa butuh puluhan detik). Muat ulang "
    "sebentar lagi — Travel OS tidak menampilkan data karangan sementara itu."
)


@dataclass
class PlacesResult:
    destination: str
    destination_norm: str
    attractions: List[Dict[str, Any]] = field(default_factory=list)
    culinary: List[Dict[str, Any]] = field(default_factory=list)
    data_source: str = DATA_SOURCE
    source_verified: bool = False
    is_simulated: bool = False
    is_stale: bool = False
    # True bila data sedang diambil di latar belakang (cache belum siap).
    loading: bool = False
    providers_status: List[Dict[str, Any]] = field(default_factory=list)
    note: str = ""

    @property
    def count(self) -> int:
        return len(self.attractions) + len(self.culinary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "destination": self.destination,
            "attractions": self.attractions,
            "culinary": self.culinary,
            "data_source": self.data_source,
            "source_verified": self.source_verified,
            "is_simulated": self.is_simulated,
            "is_stale": self.is_stale,
            "loading": self.loading,
            "providers_status": self.providers_status,
            "note": self.note,
        }


class PlacesService:
    def __init__(
        self,
        dal: Any,
        config: Any = None,
        http: Optional[AsyncHttpClient] = None,
        geocoder: Any = None,
        overpass: Any = None,
        google: Any = None,
    ):
        self.dal = dal
        self.config = config or get_config()
        places_cfg = self.config.places

        self.http = http or AsyncHttpClient(
            user_agent=places_cfg.user_agent,
            timeout_seconds=places_cfg.timeout_seconds,
            # Kebijakan Nominatim: maksimum 1 request/detik.
            min_interval_seconds=1.0,
        )
        self.geocoder = geocoder or NominatimGeocoder(dal, places_cfg, self.http)
        self.overpass = overpass or OverpassClient(places_cfg, self.http)
        self.google = (
            google if google is not None else GooglePlacesClient(places_cfg, self.http)
        )
        # Task refresh latar belakang (dedupe per destinasi) + penahan referensi
        # agar task tidak di-garbage-collect di tengah jalan.
        self._refresh_tasks: Dict[str, "asyncio.Task[Any]"] = {}
        self._background_tasks: Set["asyncio.Task[Any]"] = set()

    async def get_places(
        self,
        destination: str,
        categories: Optional[List[str]] = None,
        force_refresh: bool = False,
        allow_background_refresh: bool = False,
    ) -> PlacesResult:
        norm = normalize_destination(destination)
        resolved_categories = list(categories or CATEGORIES)
        statuses: List[Dict[str, Any]] = []

        if not norm:
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                note="Destinasi kosong.",
            )

        # 1. Cache masih segar?
        if not force_refresh and self.is_cache_fresh(norm, resolved_categories):
            stored = self._load(norm, resolved_categories)
            if stored:
                # Kunci Google Places bisa ditambahkan KAPAN SAJA. Bila tempat
                # yang tersimpan belum punya foto/rating, coba perkaya sekarang
                # (dibatasi kuota + cooldown TTL, tidak memanggil tiap request).
                if self.google is not None and getattr(self.google, "enabled", False):
                    stored, enrich_status = await self._enrich_if_due(
                        norm, resolved_categories, stored
                    )
                    if enrich_status:
                        statuses.append(enrich_status)
                return self._result(
                    destination, norm, stored, statuses, verified=True,
                    is_stale=False, note=CACHE_NOTE,
                )

        # 1b. Cache tidak segar dan pemanggil tidak mau menunggu server publik
        #     Overpass (bisa 30-45 detik): sajikan cache lama (bila ada) dan
        #     segarkan di latar belakang.
        if allow_background_refresh and not force_refresh:
            stored = self._load(norm, resolved_categories)
            self._schedule_refresh(norm, destination, resolved_categories)
            if stored:
                return self._result(
                    destination, norm, stored, statuses, verified=True,
                    is_stale=True, note=STALE_NOTE, loading=True,
                )
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                data_source=DATA_SOURCE,
                is_simulated=False,
                loading=True,
                note=REFRESHING_NOTE,
            )

        # 2. Geocode (Nominatim, dengan cache TTL panjang).
        point, geo_status = await self.geocoder.geocode(
            destination, force_refresh=force_refresh
        )
        statuses.append(geo_status)

        if point is None:
            stored = self._load(norm, resolved_categories)
            if stored:
                return self._result(
                    destination, norm, stored, statuses, verified=True,
                    is_stale=True, note=STALE_NOTE,
                )
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                providers_status=statuses,
                note=NO_DATA_NOTE,
            )

        # 3. Overpass per kategori.
        expires_at = expiry_iso(int(self.config.places.places_ttl_days))
        for category in resolved_categories:
            elements, overpass_status = await self.overpass.query(
                point.lat,
                point.lon,
                int(self.config.places.radius_meters),
                category,
            )
            statuses.append(overpass_status)

            rows = []
            for element in elements:
                data = element_to_place(
                    element, norm, category, expires_at=expires_at
                )
                if data:
                    rows.append(data)
            if rows:
                self._save(rows)

        stored = self._load(norm, resolved_categories)
        if not stored:
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                providers_status=statuses,
                note=NO_DATA_NOTE,
            )

        # 4. Enrichment Google Places (opsional, dibatasi kuota).
        if self.google is not None and getattr(self.google, "enabled", False):
            statuses.append(await self._enrich_with_google(stored))
            stored = self._load(norm, resolved_categories)

        return self._result(
            destination, norm, stored, statuses, verified=True,
            is_stale=point.is_stale, note=STALE_NOTE if point.is_stale else OSM_NOTE,
        )

    def snapshot(self, destination: str) -> PlacesResult:
        """Baca cache lokal TANPA jaringan.

        Dipakai endpoint pencarian agar respons tidak menunggu server publik
        Overpass. Data yang tersaji tetap data OSM nyata (atau kosong).
        """
        norm = normalize_destination(destination)
        if not norm:
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                note="Destinasi kosong.",
            )

        stored = self._load(norm, list(CATEGORIES))
        if not stored:
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                data_source=DATA_SOURCE,
                is_simulated=False,
                note=NO_DATA_NOTE,
            )

        fresh = all(not is_expired(place.expires_at) for place in stored)
        return self._result(
            destination, norm, stored, [], verified=True,
            is_stale=not fresh, note=CACHE_NOTE if fresh else STALE_NOTE,
        )

    # --- refresh latar belakang ----------------------------------------

    def _schedule_refresh(
        self, norm: str, destination: str, categories: List[str]
    ) -> None:
        """Jadwalkan pengambilan data OSM di latar belakang (sekali per destinasi)."""
        existing = self._refresh_tasks.get(norm)
        if existing is not None and not existing.done():
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.debug("Tidak ada event loop; refresh latar belakang dilewati.")
            return

        task = loop.create_task(self._refresh(destination, categories))
        self._refresh_tasks[norm] = task
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def _refresh(self, destination: str, categories: List[str]) -> None:
        try:
            await self.get_places(
                destination, categories=categories, force_refresh=True
            )
        except Exception as exc:  # pragma: no cover - jalur jaringan
            logger.warning("Refresh latar belakang gagal (%s): %s", destination, exc)

    async def aclose(self) -> None:
        """Batalkan refresh latar belakang yang masih berjalan (shutdown bersih)."""
        tasks = [task for task in self._background_tasks if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._background_tasks.clear()
        self._refresh_tasks.clear()

    # --- cache ---------------------------------------------------------

    def is_cache_fresh(
        self, destination: str, categories: Optional[List[str]] = None
    ) -> bool:
        norm = normalize_destination(destination)
        if not norm:
            return False
        cats = list(categories or CATEGORIES)
        stored = self._load(norm, cats)
        if not stored:
            return False

        # Setiap kategori yang diminta harus punya data DAN belum kedaluwarsa.
        # Tanpa ini, kegagalan parsial (mis. attraction gagal, culinary sukses)
        # akan dianggap "segar" dan tidak pernah dicoba ulang sampai TTL habis.
        by_category: Dict[str, List[Any]] = {}
        for place in stored:
            key = getattr(place, "category", CATEGORY_ATTRACTION)
            by_category.setdefault(key, []).append(place)

        for category in cats:
            rows = by_category.get(category) or []
            if not rows:
                return False
            if any(is_expired(place.expires_at) for place in rows):
                return False
        return True

    def _load(self, norm: str, categories: List[str]) -> List[Any]:
        if self.dal is None:
            return []
        try:
            return self.dal.get_places(norm, categories)
        except Exception as exc:
            logger.warning("Gagal membaca tabel places: %s", exc)
            return []

    def _save(self, rows: List[Dict[str, Any]]) -> int:
        if self.dal is None:
            return 0
        try:
            from ..database.models import Place

            places = [Place(**row) for row in rows]
            return self.dal.upsert_places(places)
        except Exception as exc:
            logger.warning("Gagal menyimpan places: %s", exc)
            return 0

    # --- helpers -------------------------------------------------------

    def _result(
        self,
        destination: str,
        norm: str,
        stored: List[Any],
        statuses: List[Dict[str, Any]],
        *,
        verified: bool,
        is_stale: bool,
        note: str,
        loading: bool = False,
    ) -> PlacesResult:
        limit = int(getattr(self.config.places, "max_places_per_category", 40))
        ranked = self._rank(stored)

        attractions = [
            place_to_ui(place)
            for place in ranked
            if getattr(place, "category", CATEGORY_ATTRACTION) == CATEGORY_ATTRACTION
        ][:limit]
        culinary = [
            place_to_ui(place)
            for place in ranked
            if getattr(place, "category", CATEGORY_ATTRACTION) == CATEGORY_CULINARY
        ][:limit]

        return PlacesResult(
            destination=destination,
            destination_norm=norm,
            attractions=attractions,
            culinary=culinary,
            data_source=DATA_SOURCE,
            source_verified=bool(verified and (attractions or culinary)),
            is_simulated=False,
            is_stale=is_stale,
            loading=loading,
            providers_status=statuses,
            note=note,
        )

    @staticmethod
    def _rank(places: List[Any]) -> List[Any]:
        """Urutkan tempat: yang punya foto/rating/jam operasional didahulukan.

        OSM tidak punya rating, jadi kelengkapan data dipakai sebagai proksi
        kualitas tampilan (bukan klaim popularitas).
        """

        def sort_key(place: Any):
            completeness = (
                (1 if getattr(place, "photo_url", None) else 0)
                + (1 if getattr(place, "rating", None) else 0)
                + (1 if getattr(place, "opening_hours", None) else 0)
                + (1 if getattr(place, "address", None) else 0)
            )
            return (-completeness, (getattr(place, "name", "") or "").lower())

        return sorted(places, key=sort_key)

    async def _enrich_if_due(
        self, norm: str, categories: List[str], stored: List[Any]
    ) -> "tuple[List[Any], Optional[Dict[str, Any]]]":
        """Perkaya cache lama bila kunci Google baru diaktifkan.

        Kembalikan ``(stored, status)``; ``status=None`` bila tidak ada yang
        dikerjakan (tidak ada kandidat, atau masih dalam cooldown TTL). Marker
        cooldown disimpan di ``geo_cache`` (tanpa perlu perubahan skema).
        """
        if not any(not getattr(place, "photo_url", None) for place in stored):
            return stored, None

        marker_key = f"google_enrich:{norm}"
        try:
            marker = self.dal.get_geo_cache(marker_key)
        except Exception:  # pragma: no cover - DB opsional di beberapa jalur
            marker = None
        if marker and not is_expired(marker.expires_at):
            return stored, None

        status = await self._enrich_with_google(stored)
        try:
            self.dal.upsert_geo_cache(
                GeoCacheEntry(
                    query_norm=marker_key,
                    lat=0.0,
                    lon=0.0,
                    display_name=norm,
                    provider="google_places",
                    fetched_at=datetime.now().isoformat(),
                    expires_at=expiry_iso(int(self.config.places.google_ttl_days)),
                )
            )
        except Exception:  # pragma: no cover
            pass
        return self._load(norm, categories), status

    async def _enrich_with_google(self, stored: List[Any]) -> Dict[str, Any]:
        limit = int(self.config.places.max_google_calls_per_search)
        # Utamakan tempat yang paling lengkap/berguna untuk ditampilkan.
        ranked = self._rank(stored)
        candidates = [
            place for place in ranked
            if not getattr(place, "rating", None) or not getattr(place, "photo_url", None)
        ][:limit]

        enriched = 0
        for place in candidates:
            query = f"{place.name} {place.destination_norm}".strip()
            data = await self.google.search_place(query, lat=place.lat, lon=place.lon)
            if not data:
                continue
            place.rating = data.get("rating") or place.rating
            place.rating_count = data.get("rating_count") or place.rating_count
            place.photo_url = data.get("photo_url") or place.photo_url
            self._save([dict(place.__dict__)])
            enriched += 1

        return self.google.status(
            True, count=enriched,
            note=f"{enriched} tempat diperkaya (rating/foto) via Google Places.",
        )
