"""Orkestrasi sumber tempat wisata & kuliner (Fase 2).

Alur: cache (TTL) -> geocode Nominatim -> Overpass per kategori -> enrichment
Google Places (opsional) -> simpan ke SQLite.

Prinsip: bila sumber eksternal gagal dan cache tidak ada, hasilnya KOSONG
dengan catatan jujur â€” Travel OS tidak mengarang tempat wisata/kuliner.
"""

from __future__ import annotations

import asyncio
import json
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
from .wikimedia import WikimediaClient
from .mapping import (
    CATEGORY_ATTRACTION,
    CATEGORY_CULINARY,
    CATEGORY_LODGING,
    CATEGORIES,
    element_to_place,
    normalize_destination,
    place_image_url,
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
    "sebentar lagi â€” Travel OS tidak menampilkan data karangan sementara itu."
)
PARTIAL_REFRESH_NOTE = (
    "Data tempat sudah tersedia dari OpenStreetMap; pembaruan foto dan "
    "kelengkapan data masih berjalan di latar belakang."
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
    lodging: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.attractions) + len(self.culinary) + len(self.lodging)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "destination": self.destination,
            "attractions": self.attractions,
            "culinary": self.culinary,
            "lodging": self.lodging,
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
        wikimedia: Any = None,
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
            google if google is not None else GooglePlacesClient(places_cfg, self.http, dal=dal)
        )
        self.wikimedia = (
            wikimedia
            if wikimedia is not None
            else WikimediaClient(
                http
                or AsyncHttpClient(
                    user_agent=places_cfg.user_agent,
                    timeout_seconds=8.0,
                    min_interval_seconds=0.05,
                )
            )
        )
        # Task refresh latar belakang (dedupe per destinasi) + penahan referensi
        # agar task tidak di-garbage-collect di tengah jalan.
        self._refresh_tasks: Dict[str, "asyncio.Task[Any]"] = {}
        self._background_tasks: Set["asyncio.Task[Any]"] = set()
        self._cleanup_scheduled = False

    async def get_places(
        self,
        destination: str,
        categories: Optional[List[str]] = None,
        force_refresh: bool = False,
        allow_background_refresh: bool = False,
        wait_seconds: float = 0.0,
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
                if self.wikimedia is not None and getattr(self.wikimedia, "enabled", False):
                    stored, wiki_status = await self._enrich_wikimedia_if_due(
                        norm, resolved_categories, stored
                    )
                    if wiki_status:
                        statuses.append(wiki_status)
                return self._result(
                    destination, norm, stored, statuses, verified=True,
                    is_stale=False, note=CACHE_NOTE,
                )
            # Cache sah tetapi memang kosong: sumber sudah dicek dan tidak ada
            # tempat pada radius ini. Jangan tembak Overpass berulang kali.
            return PlacesResult(
                destination=destination,
                destination_norm=norm,
                data_source=DATA_SOURCE,
                is_simulated=False,
                note=NO_DATA_NOTE,
            )

        # 1b. Cache tidak segar dan pemanggil tidak mau menunggu server publik
        #     Overpass (bisa 30-45 detik): sajikan cache lama (bila ada) dan
        #     segarkan di latar belakang.
        if allow_background_refresh and not force_refresh:
            # Pemanggil yang butuh data siap (mis. generate itinerary) boleh
            # menunggu sekali dengan batas waktu; bila lewat batas, baru
            # dialihkan ke refresh latar belakang.
            if wait_seconds > 0:
                try:
                    return await asyncio.wait_for(
                        self.get_places(
                            destination,
                            categories=resolved_categories,
                            force_refresh=True,
                        ),
                        timeout=float(wait_seconds),
                    )
                except asyncio.TimeoutError:
                    logger.info(
                        "Pengambilan tempat %s melewati %.0fs; dialihkan ke "
                        "refresh latar belakang.",
                        norm,
                        wait_seconds,
                    )
                    self._schedule_refresh(norm, destination, resolved_categories)
                    stored = self._load(norm, resolved_categories)
                    if stored:
                        fresh = all(
                            not is_expired(place.expires_at) for place in stored
                        )
                        return self._result(
                            destination, norm, stored, statuses, verified=True,
                            is_stale=not fresh, note=PARTIAL_REFRESH_NOTE,
                            loading=True,
                        )
                    return PlacesResult(
                        destination=destination,
                        destination_norm=norm,
                        data_source=DATA_SOURCE,
                        is_simulated=False,
                        loading=True,
                        note=REFRESHING_NOTE,
                    )

            stored = self._load(norm, resolved_categories)
            self._schedule_refresh(norm, destination, resolved_categories)
            if stored:
                if self.wikimedia is not None and getattr(self.wikimedia, "enabled", False):
                    stored, wiki_status = await self._enrich_wikimedia_if_due(
                        norm, resolved_categories, stored
                    )
                    if wiki_status:
                        statuses.append(wiki_status)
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
            # Tandai kategori ini SUDAH berhasil diambil (walau hasilnya 0),
            # supaya destinasi yang memang tidak punya kuliner/atraksi tidak
            # ditembak ulang ke Overpass pada setiap permintaan.
            if overpass_status.get("ok"):
                self._mark_category_fetched(norm, category)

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

        # 5. Fallback foto gratis via Wikipedia/Wikimedia Commons (tanpa API key).
        if self.wikimedia is not None and getattr(self.wikimedia, "enabled", False):
            statuses.append(await self._enrich_with_wikimedia(stored))
            self._mark_enrichment_done(f"wikimedia_enrich_v5:{norm}", norm, "wikimedia")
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
            if rows:
                if any(is_expired(place.expires_at) for place in rows):
                    return False
            elif not self._category_fetched(norm, category):
                # Kategori kosong dan belum pernah berhasil diambil: anggap
                # belum segar agar dicoba lagi (kegagalan parsial).
                return False
        return True

    def _category_fetched(self, norm: str, category: str) -> bool:
        """True bila kategori ini pernah berhasil diambil untuk destinasi ini."""
        marker_key = f"places_fetch:{norm}:{category}"
        try:
            marker = self.dal.get_geo_cache(marker_key)
        except Exception:  # pragma: no cover - DB opsional di beberapa jalur
            marker = None
        return bool(marker and not is_expired(marker.expires_at))

    def _mark_category_fetched(self, norm: str, category: str) -> None:
        try:
            self.dal.upsert_geo_cache(
                GeoCacheEntry(
                    query_norm=f"places_fetch:{norm}:{category}",
                    lat=0.0,
                    lon=0.0,
                    display_name=norm,
                    provider=DATA_SOURCE,
                    fetched_at=datetime.now().isoformat(),
                    expires_at=expiry_iso(int(self.config.places.places_ttl_days)),
                )
            )
        except Exception:  # pragma: no cover
            pass

    def _load(self, norm: str, categories: List[str]) -> List[Any]:
        if self.dal is None:
            return []
        try:
            places = self.dal.get_places(norm, categories)
        except Exception as exc:
            logger.warning("Gagal membaca tabel places: %s", exc)
            return []
        cleaned = self._drop_mismatched_photos(places)
        # Bersihkan foto yang salah dari database sekali, supaya tidak
        # ditampilkan lagi di request berikutnya.
        dropped = [p.place_key for p in places if not getattr(p, "photo_url", None)]
        if dropped and not self._cleanup_scheduled:
            self._cleanup_scheduled = True
            try:
                self.dal.clear_place_photos(dropped)
            except Exception as exc:
                logger.warning("Gagal membersihkan foto yang salah: %s", exc)
            finally:
                self._cleanup_scheduled = False
        return cleaned

    @staticmethod
    def _drop_mismatched_photos(places: List[Any]) -> List[Any]:
        """Kosongkan foto yang bukan milik tempat ini.

        Foto yang identik dipakai lebih dari satu tempat (mis. logo rantai
        restoran, atau URL yang salah pasang) tidak bisa dijamin mewakili
        masing-masing tempat, jadi lebih jujur dikosongkan daripada menampilkan
        gambar yang salah. ``place_image_url`` juga menolak lambang/logo.
        """
        owners: Dict[str, str] = {}
        reused = set()
        for place in places:
            url = getattr(place, "photo_url", None)
            if not url:
                continue
            owner = getattr(place, "place_key", None)
            if url in owners and owners[url] != owner:
                reused.add(url)
            else:
                owners[url] = owner

        for place in places:
            url = getattr(place, "photo_url", None)
            if not url:
                continue
            if url in reused or place_image_url(place) is None:
                place.photo_url = None
        return places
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
        ranked = self._dedupe(self._rank(stored))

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

        lodging = [
            place_to_ui(place)
            for place in ranked
            if getattr(place, "category", None) == CATEGORY_LODGING
        ][:limit]

        return PlacesResult(
            destination=destination,
            destination_norm=norm,
            attractions=attractions,
            culinary=culinary,
            lodging=lodging,
            data_source=DATA_SOURCE,
            source_verified=bool(verified and (attractions or culinary or lodging)),
            is_simulated=False,
            is_stale=is_stale,
            loading=loading,
            providers_status=statuses,
            note=note,
        )

    @staticmethod
    def _dedupe(places: List[Any]) -> List[Any]:
        """Buang duplikat nama dalam kategori yang sama (mis. Istana Maimun)."""
        seen = set()
        unique: List[Any] = []
        for place in places:
            name = (getattr(place, "name", "") or "").strip().lower()
            category = getattr(place, "category", CATEGORY_ATTRACTION)
            key = (name, category)
            if name and key in seen:
                continue
            if name:
                seen.add(key)
            unique.append(place)
        return unique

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
        if not any(not place_image_url(place) for place in stored):
            return stored, None

        marker_key = f"google_enrich:{norm}"
        if self._is_enrichment_marked(marker_key):
            return stored, None

        status = await self._enrich_with_google(stored)
        self._mark_enrichment_done(marker_key, norm, "google_places")
        return self._load(norm, categories), status

    async def _enrich_wikimedia_if_due(
        self, norm: str, categories: List[str], stored: List[Any]
    ) -> "tuple[List[Any], Optional[Dict[str, Any]]]":
        """Perkaya cache lama yang belum punya foto memakai Wikipedia/Wikimedia."""
        if not any(not getattr(place, "photo_url", None) for place in stored):
            return stored, None

        marker_key = f"wikimedia_enrich_v5:{norm}"
        if self._is_enrichment_marked(marker_key):
            return stored, None

        status = await self._enrich_with_wikimedia(stored)
        self._mark_enrichment_done(marker_key, norm, "wikimedia")
        return self._load(norm, categories), status

    def _is_enrichment_marked(self, marker_key: str) -> bool:
        try:
            marker = self.dal.get_geo_cache(marker_key)
        except Exception:  # pragma: no cover - DB opsional di beberapa jalur
            marker = None
        return bool(marker and not is_expired(marker.expires_at))

    def _mark_enrichment_done(self, marker_key: str, norm: str, provider: str) -> None:
        try:
            self.dal.upsert_geo_cache(
                GeoCacheEntry(
                    query_norm=marker_key,
                    lat=0.0,
                    lon=0.0,
                    display_name=norm,
                    provider=provider,
                    fetched_at=datetime.now().isoformat(),
                    expires_at=expiry_iso(int(self.config.places.google_ttl_days)),
                )
            )
        except Exception:  # pragma: no cover
            pass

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
            data = await self.google.search_place(query, lat=place.lat, lon=place.lon, name=place.name)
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

    async def _enrich_with_wikimedia(self, stored: List[Any]) -> Dict[str, Any]:
        limit = int(getattr(self.config.places, "max_wikimedia_calls_per_search", 30))
        candidates = []
        for place in self._rank(stored):
            if place_image_url(place):
                continue
            raw = getattr(place, "raw_json", None)
            try:
                tags = json.loads(raw) if raw else {}
            except (TypeError, ValueError):
                tags = {}
            candidates.append((place, tags if isinstance(tags, dict) else {}))
        # Public identity tags provide a better match than a text search.
        candidates.sort(key=lambda entry: not any(
            entry[1].get(key) for key in ("wikimedia_commons", "wikidata", "wikipedia")
        ))
        candidates = candidates[:limit]
        sem = asyncio.Semaphore(5)

        async def _lookup(place: Any, tags: Dict[str, Any]) -> Optional[str]:
            kwargs = {
                "destination": getattr(place, "destination_norm", "") or "",
                "wikipedia_tag": tags.get("wikipedia"),
                "commons_tag": tags.get("wikimedia_commons"),
            }
            if tags.get("wikidata"):
                kwargs["wikidata_tag"] = tags["wikidata"]
            lat = getattr(place, "lat", None)
            lon = getattr(place, "lon", None)
            if lat is not None and lon is not None:
                kwargs["lat"] = float(lat)
                kwargs["lon"] = float(lon)
            async with sem:
                return await self.wikimedia.search_image(place.name, **kwargs)

        urls = await asyncio.gather(*(_lookup(place, tags) for place, tags in candidates), return_exceptions=True)
        enriched = 0
        seen: Dict[str, str] = {}
        for (place, _), photo_url in zip(candidates, urls):
            if not isinstance(photo_url, str) or not photo_url:
                continue
            # Satu foto hanya untuk satu tempat: jika URL ini sudah dipakai
            # tempat lain, jangan dipasangkan lagi (hindari foto tertukar).
            owner = seen.get(photo_url)
            if owner is not None and owner != place.place_key:
                continue
            seen[photo_url] = place.place_key
            place.photo_url = photo_url
            self._save([dict(place.__dict__)])
            enriched += 1

        return self.wikimedia.status(
            True, count=enriched,
            note=f"{enriched} tempat diperkaya (foto) via Wikipedia/Wikimedia.",
        )
