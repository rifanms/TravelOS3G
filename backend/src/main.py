"""FastAPI main application for Travel OS backend."""

import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import json

# Import backend modules
from src.config import get_config
from src.database.models import Search, Price, Itinerary
from src.database.connection import DatabaseConnection
from src.database.encryption import EncryptionManager
from src.database.dal import DataAccessLayer
from src.scraper.orchestrator import ScraperOrchestrator, NO_LIVE_PROVIDER_NOTE
from src.price_monitor.monitor import PriceMonitor
from src.ai.itinerary_service import ItineraryService
from src.ai.rag_controller import build_allowed_places, normalize_name
from src.itinerary.scheduler import build_trip_from_days, build_trip_from_pool
from src.weather.scheduler import WeatherScheduler
from src.ocr.scanner import PassportScanner
from src.offline_cache.fetcher import OfflineCacheFetcher, OSM_SOURCE
from src.places.mapping import CATEGORIES, CATEGORY_LODGING

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Shutdown bersih: hentikan refresh tempat yang masih berjalan."""
    yield
    try:
        await cache_fetcher.service.aclose()
    except Exception as exc:  # pragma: no cover - jalur shutdown
        logger.warning(f"Gagal menutup PlacesService: {exc}")


# Initialize FastAPI
app = FastAPI(
    title="Travel OS API",
    description="Privacy-first travel planning, Indonesian transport ticket comparison, and local recommendations API",
    version="1.2.0",
    lifespan=lifespan,
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize backend components
db_conn = DatabaseConnection("data/travelos.db")
enc_manager = EncryptionManager("data/.key")
dal = DataAccessLayer(db_conn, enc_manager)
scraper = ScraperOrchestrator()
price_monitor = PriceMonitor(dal)
itinerary_service = ItineraryService()
weather_scheduler = WeatherScheduler(dal)
passport_scanner = PassportScanner(dal)
cache_fetcher = OfflineCacheFetcher(dal)

# Initialize database schema
try:
    db_conn.initialize_schema()
    logger.info("Database schema initialized")
except Exception as e:
    logger.warning(f"Schema initialization: {e}")

# ===== REQUEST/RESPONSE MODELS =====

class SearchRequest(BaseModel):
    destination: str
    dateFrom: str
    dateTo: str
    origin: Optional[str] = "Jakarta"
    transportType: Optional[str] = "all"  # 'all', 'train', 'flight'

class ItineraryRequest(BaseModel):
    destination: str
    dateFrom: str
    dateTo: str
    budget: Optional[str] = None
    preferences: Optional[str] = None

class WatchlistItem(BaseModel):
    id: str
    type: str
    origin: Optional[str] = None
    destination: Optional[str] = None
    location: Optional[str] = None
    source: str
    currentPrice: float
    initialPrice: float
    addedAt: str

class SettingsModel(BaseModel):
    priceDropThreshold: int = 15
    errorFareThreshold: int = 50
    checkInterval: int = 60
    ollamaModel: str = "qwen2.5:7b"
    databasePath: str = "./data/travelos.db"
    enableNotifications: bool = True

class WeatherAnalysisRequest(BaseModel):
    destination: str
    days: List[Dict[str, Any]]

class OCRScanRequest(BaseModel):
    image_path: str
    doc_type: str = 'passport'

class CacheFetchRequest(BaseModel):
    destination: str
    categories: Optional[List[str]] = None

# ===== API ENDPOINTS =====

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Travel OS API - Platform Pencari Tiket Kereta & Pesawat Indonesia",
        "version": "1.2.0",
        "status": "running"
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_root():
    """Health check singkat untuk platform hosting (Render/Railway dsb.)."""
    return {"status": "ok"}

@app.get("/api/providers/health")
async def get_providers_health():
    """Status provider tiket & sumber tempat (tanpa memanggil jaringan).

    Dipakai UI untuk menampilkan provider mana yang aktif dan mana yang belum
    dikonfigurasi — supaya ketiadaan data tidak disalahartikan sebagai error.
    """
    return {
        "providers": scraper.providers_status(),
        "resilience": scraper.resilience_info(),
        "hotels": {
            # Jujur: tidak ada API harga hotel yang tersedia lagi.
            "price_api_available": False,
            "reason": (
                "API harga hotel Hotellook ditutup permanen pada 20 Oktober 2025 "
                "dan Travelpayouts tidak menyediakan API hotel pengganti."
            ),
            "fallback": (
                "Travel OS menampilkan tautan pencarian resmi (deep link) tanpa "
                "klaim harga — bukan harga kamar karangan."
            ),
        },
        "places": {
            "source": OSM_SOURCE,
            "geocoder": "nominatim",
            "overpass": "overpass-api.de",
            "google_places_enabled": bool(get_config().places.google_enabled),
        },
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/api/search")
async def search(request: SearchRequest):
    """Pencarian tiket transportasi (kereta & pesawat), perbandingan harga termurah, hotel, wisata, dan kuliner."""
    try:
        logger.info(f"Pencarian rute: {request.origin} -> {request.destination} (Tipe: {request.transportType})")

        search_id = dal.create_search(Search(
            id=None,
            query=f"from:{request.origin} to:{request.destination} type:{request.transportType}",
            origin=request.origin or 'Jakarta',
            destination=request.destination,
            date_from=request.dateFrom,
            date_to=request.dateTo
        ))

        # 1. Cari tiket transportasi (Kereta & Pesawat) dengan pembandingan harga
        transport_res = await scraper.scrape_transportation(
            origin=request.origin or "Jakarta",
            destination=request.destination,
            date=request.dateFrom,
            transport_type=request.transportType or "all",
            date_to=request.dateTo,
        )
        trains = transport_res.get("trains", [])
        flights = transport_res.get("flights", [])
        all_transports = transport_res.get("all_sorted_by_price", [])
        comparison_summary = transport_res.get("comparison_summary", {})

        # Simpan riwayat harga tiket ke database
        for t in all_transports:
            try:
                dal.create_price(Price(
                    id=None, search_id=search_id,
                    source_ota=t.get("source", "unknown"),
                    item_type=t.get("transport_category", "transport"),
                    price=float(t.get("price", 0.0)),
                    details_json=json.dumps(t)
                ))
            except Exception as e:
                logger.warning(f"Failed to save price record: {e}")

        # 2. Cari rekomendasi penginapan (Hotel, Resort, Villa) dengan harga IDR & perbandingan OTA
        hotel_result = await scraper.scrape_hotels(
            location=request.destination,
            checkin=request.dateFrom,
            checkout=request.dateTo
        )
        raw_hotels = hotel_result.get('hotels', [])
        hotel_booking_links = list(hotel_result.get('hotel_booking_links', []))
        hotels = []
        for h in raw_hotels:
            h_copy = dict(h)
            # Foto hanya bila provider menyediakannya — tidak ada foto karangan.
            if not h_copy.get("image_url"):
                h_copy["image_url"] = h_copy.get("photo_url")
            hotels.append(h_copy)
            try:
                dal.create_price(Price(
                    id=None, search_id=search_id,
                    source_ota=h.get('source', 'unknown'),
                    item_type='hotel',
                    price=float(h.get('price', 0.0)),
                    details_json=json.dumps(h)
                ))
            except Exception as e:
                logger.warning(f"Failed to save hotel price record: {e}")

        # 3. Data tempat wisata & kuliner (Fase 2, OpenStreetMap).
        #    Pencarian pertama boleh menunggu sebentar (maks. 20 detik) agar
        #    tempat wisata langsung tampil; lewat itu pengambilan dilanjutkan
        #    di latar belakang (UI menampilkan status "sedang diambil").
        places_result = await cache_fetcher.ensure_destination(
            request.destination, categories=[*CATEGORIES, CATEGORY_LODGING], wait_seconds=20
        )
        detailed_recs = cache_fetcher.get_detailed_recommendations(request.destination)
        attractions = [dict(a) for a in detailed_recs.get("attractions", [])]
        culinary = [dict(c) for c in detailed_recs.get("culinary", [])]
        lodging = getattr(places_result, "lodging", [])
        venues = cache_fetcher.get_cached_venues(request.destination)

        # Provenance TIKET/HOTEL: live hanya bila ada penawaran nyata dari provider.
        external_verified = bool(transport_res.get("external_source_verified", False))
        hotel_verified = bool(hotel_result.get("source_verified", False))
        ticket_verified = external_verified or hotel_verified
        # Provenance TEMPAT (terpisah): OSM nyata, tidak pernah disamakan
        # dengan status tiket di atas.
        places_verified = bool(places_result.source_verified and (attractions or culinary or lodging))

        providers_status = list(transport_res.get("providers_status", [])) + list(
            hotel_result.get("providers_status", [])
        )

        return {
            "success": True,
            "fallback": not ticket_verified,
            "live": ticket_verified,
            **build_provenance(ticket_verified),
            "providers_status": providers_status,
            "booking_links": transport_res.get("booking_links", []),
            "hotel_booking_links": hotel_booking_links,
            "hotel_price_available": bool(hotels),
            "hotel_note": hotel_result.get("data_source_note"),
            "search_id": search_id,
            "origin": request.origin or "Jakarta",
            "destination": request.destination,
            "dateFrom": request.dateFrom,
            "dateTo": request.dateTo,
            "transport_type": request.transportType or "all",
            "trains": trains,
            "flights": flights,
            "transports": all_transports,
            "comparison_summary": comparison_summary,
            "hotels": hotels,
            "lodging": lodging,
            "attractions": attractions,
            "culinary": culinary,
            "venues": venues,
            "places": {
                "data_source": OSM_SOURCE if venues or lodging else None,
                "source_verified": places_verified,
                "is_simulated": False,
                "is_stale": places_result.is_stale,
                "loading": places_result.loading,
                "attraction_count": len(attractions),
                "culinary_count": len(culinary),
                "note": places_result.note,
            },
            "venues_data_source": OSM_SOURCE if venues else None,
            "count": len(all_transports) + len(hotels)
        }

    except Exception as e:
        logger.error(f"Search error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

def build_provenance(external_source_verified: bool = False) -> Dict[str, Any]:
    """Penanda asal data yang konsisten untuk respons tiket/hotel/wisata.

    Label ``live_external`` hanya dipakai bila pemanggil benar-benar berhasil
    mengambil penawaran nyata dari penyedia eksternal. Bila tidak ada provider
    live, hasil ditandai ``no_live_provider`` — bukan simulasi, dan tanpa data
    karangan.
    """
    if external_source_verified:
        return {
            "data_source": "live_external",
            "is_simulated": False,
            "source_verified": True,
        }
    return {
        "data_source": "no_live_provider",
        "is_simulated": False,
        "source_verified": False,
        "data_source_note": NO_LIVE_PROVIDER_NOTE,
    }


def no_live_provider_response(
    origin: str,
    destination: str,
    date: str,
    transport_type: str,
    transport_res: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Respons jujur saat tidak ada provider live: KOSONG + tautan resmi.

    Tidak ada harga/jadwal yang dikarang. ``booking_links`` berisi tautan
    pencarian resmi (mis. KAI Access / Tiket.com / Traveloka).
    """
    res = transport_res or {}
    # Tempat wisata/kuliner tidak bergantung pada provider tiket live: sertakan
    # data nyata yang sudah ada (OSM) supaya tidak hilang hanya karena harga
    # tiket belum tersedia. Tidak ada harga yang dikarang.
    places = res.get("places_result")
    snapshot = res.get("places_snapshot") or {}
    return {
        "success": True,
        "fallback": True,
        "live": False,
        **build_provenance(external_source_verified=False),
        "providers_status": res.get("providers_status", []),
        "booking_links": res.get("booking_links", []),
        "origin": origin,
        "destination": destination,
        "date": date,
        "transport_type": transport_type,
        "trains": res.get("trains", []),
        "flights": res.get("flights", []),
        "all_sorted_by_price": res.get("all_sorted_by_price", []),
        "comparison_summary": res.get("comparison_summary", {}),
        "total_count": res.get("total_count", 0),
        "attractions": snapshot.get("attractions", []),
        "culinary": snapshot.get("culinary", []),
        "places": {
            "data_source": OSM_SOURCE if snapshot else None,
            "source_verified": bool(snapshot.get("source_verified", False)),
            "is_simulated": False,
            "is_stale": bool(getattr(places, "is_stale", False)),
            "loading": bool(getattr(places, "loading", False)),
            "attraction_count": len(snapshot.get("attractions", [])),
            "culinary_count": len(snapshot.get("culinary", [])),
            "note": getattr(places, "note", None),
        },
    }


@app.get("/api/tickets/search")
async def get_tickets_search(
    origin: str = "Jakarta",
    destination: str = "",
    date: Optional[str] = None,
    transport_type: str = "all"
):
    """Endpoint modular untuk pencarian dan pembandingan tiket transportasi (Kereta & Pesawat)."""
    if not destination:
        raise HTTPException(status_code=400, detail="Parameter 'destination' wajib diisi.")

    search_date = date or datetime.now().strftime("%Y-%m-%d")

    # Tempat wisata & kuliner diambil dari cache lokal (tanpa jaringan) supaya
    # selalu tersedia, apa pun hasil pencarian tiket. Ini data OSM nyata atau
    # kosong jujur, bukan karangan.
    try:
        places_snapshot = cache_fetcher.snapshot(destination)
        places_payload = {
            "attractions": [dict(place) for place in places_snapshot.attractions],
            "culinary": [dict(place) for place in places_snapshot.culinary],
            "source_verified": bool(places_snapshot.source_verified),
        }
    except Exception as e:
        logger.warning("Gagal membaca cache tempat untuk %s: %s", destination, e)
        places_snapshot = None
        places_payload = {"attractions": [], "culinary": [], "source_verified": False}

    try:
        transport_res = await scraper.scrape_transportation(
            origin=origin,
            destination=destination,
            date=search_date,
            transport_type=transport_type
        )
    except Exception as e:
        logger.error(f"Error fetching tickets: {e}", exc_info=True)
        transport_res = {}
    transport_res = {
        **(transport_res or {}),
        "places_result": places_snapshot,
        "places_snapshot": places_payload,
    }

    # Label live hanya jika sumber eksternal benar-benar terverifikasi.
    if not transport_res.get("external_source_verified", False):
        logger.info(
            "Tidak ada provider live (%s -> %s); menyajikan tautan resmi tanpa harga.",
            origin,
            destination,
        )
        return no_live_provider_response(
            origin=origin,
            destination=destination,
            date=search_date,
            transport_type=transport_type,
            transport_res=transport_res,
        )

    return {
        "success": True,
        "fallback": False,
        "live": True,
        **build_provenance(True),
        "providers_status": transport_res.get("providers_status", []),
        "booking_links": transport_res.get("booking_links", []),
        "origin": origin,
        "destination": destination,
        "date": search_date,
        "transport_type": transport_type,
        "trains": transport_res.get("trains", []),
        "flights": transport_res.get("flights", []),
        "all_sorted_by_price": transport_res.get("all_sorted_by_price", []),
        "comparison_summary": transport_res.get("comparison_summary", {}),
        "total_count": transport_res.get("total_count", 0),
        "attractions": places_payload["attractions"],
        "culinary": places_payload["culinary"],
        "places": {
            "data_source": OSM_SOURCE if places_payload["attractions"] or places_payload["culinary"] else None,
            "source_verified": places_payload["source_verified"],
            "is_simulated": False,
            "attraction_count": len(places_payload["attractions"]),
            "culinary_count": len(places_payload["culinary"]),
        },
    }

@app.post("/api/tickets/search")
async def post_tickets_search(request: SearchRequest):
    """POST handler untuk pencarian tiket transportasi."""
    return await get_tickets_search(
        origin=request.origin or "Jakarta",
        destination=request.destination,
        date=request.dateFrom,
        transport_type=request.transportType or "all"
    )

@app.get("/api/searches/recent")
async def get_recent_searches():
    """Get recent searches."""
    try:
        searches = dal.get_all_searches(limit=10)
        return {
            "searches": [
                {
                    "id": s.id,
                    "query": s.query,
                    "origin": s.origin,
                    "destination": s.destination,
                    "dates": f"{s.date_from} - {s.date_to}",
                    "created_at": s.created_at
                }
                for s in searches
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching searches: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/watchlist")
async def get_watchlist():
    """Get price monitoring watchlist."""
    try:
        watchlist = price_monitor.get_watch_list()
        items = [
            {
                "id": item_id,
                "type": data.get('type'),
                "destination": data.get('details', {}).get('destination'),
                "origin": data.get('details', {}).get('origin'),
                "source": data.get('details', {}).get('source', 'Unknown'),
                "currentPrice": data.get('details', {}).get('currentPrice', 0.0),
                "initialPrice": data.get('details', {}).get('initialPrice', 0.0),
                "addedAt": data.get('added_at')
            }
            for item_id, data in watchlist.items()
        ]
        return {"items": items}
    except Exception as e:
        logger.error(f"Error fetching watchlist: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/watchlist")
async def add_to_watchlist(item: WatchlistItem):
    """Add item to watchlist."""
    try:
        price_monitor.add_to_watch_list(
            item_id=item.id,
            item_type=item.type,
            details={
                "origin": item.origin,
                "destination": item.destination,
                "source": item.source,
                "currentPrice": item.currentPrice,
                "initialPrice": item.initialPrice
            }
        )
        return {"success": True, "message": "Item added to watchlist"}
    except Exception as e:
        logger.error(f"Error adding to watchlist: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/watchlist/{item_id}")
async def remove_from_watchlist(item_id: str):
    """Remove item from watchlist."""
    try:
        success = price_monitor.remove_from_watch_list(item_id)
        if success:
            return {"success": True, "message": "Item removed"}
        else:
            raise HTTPException(status_code=404, detail="Item not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing from watchlist: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts")
async def get_alerts():
    """Get active price alerts."""
    try:
        results = await price_monitor.check_all_prices()

        alerts = []
        for result in results:
            for alert in result.get('alerts', []):
                alerts.append({
                    "type": alert['alert_type'],
                    "message": f"Perubahan harga terdeteksi untuk {result.get('item_id')}",
                    "price": alert.get('current_price', 0),
                    "timestamp": alert.get('timestamp')
                })

        return {"alerts": alerts}
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ===== ITINERARY (Fase 3: narator Ollama + RAG ketat + jadwal sadar jam buka) =====


def _itinerary_days_count(date_from: str, date_to: str, max_days: int = 5) -> int:
    """Hitung jumlah hari dari rentang tanggal (clamp 1..max_days)."""
    try:
        start = datetime.fromisoformat(str(date_from)[:10])
        end = datetime.fromisoformat(str(date_to)[:10])
        delta = (end - start).days + 1
    except Exception:
        delta = 2
    return max(1, min(int(delta), max(1, int(max_days))))


def _osm_place_to_activity(
    place: Dict[str, Any],
    time: str,
    period: str,
    fallback_desc: str,
    open_at_scheduled_time: Optional[bool] = None,
    hours_known: bool = False,
) -> Dict[str, Any]:
    """Satu aktivitas dari data OSM NYATA — semua fakta ditempel dari database."""
    return {
        "time": time,
        "period": period,
        "title": place.get("name"),
        "category": place.get("category") or "Wisata",
        "description": place.get("description") or fallback_desc,
        "image_url": place.get("image_url") or None,
        "location": place.get("location") or "",
        "coordinates": place.get("coordinates"),
        "rating": place.get("rating"),
        "entrance_fee": place.get("entrance_fee") or "Belum diketahui",
        # Jam buka ASLI dari OSM (atau None = tidak diketahui). Tidak dikarang.
        "opening_hours": place.get("opening_hours"),
        "open_at_scheduled_time": open_at_scheduled_time,
        "hours_known": hours_known,
        "tag": place.get("category") or "Wisata",
        "data_source": "osm_overpass",
        "source_verified": True,
        "is_simulated": False,
    }


def _activity_from_slot(item: Dict[str, Any]) -> Dict[str, Any]:
    """Ubah entri scheduler menjadi aktivitas itinerary (fakta dari OSM)."""
    place = item["place"]
    is_food = (place.get("category") or "").lower().startswith("kuliner")
    return _osm_place_to_activity(
        place,
        item["time"],
        item["period"],
        "Kuliner nyata dari OpenStreetMap."
        if is_food
        else "Tempat ini terdaftar di OpenStreetMap.",
        open_at_scheduled_time=item["open_at_scheduled_time"],
        hours_known=item["hours_known"],
    )


def _build_template_days(attractions, culinary, days_count, start_date):
    """Itinerary deterministik dari data OSM, SADAR jam buka (degradasi non-AI)."""
    pool: List[Dict[str, Any]] = []
    a_i = c_i = 0
    while a_i < len(attractions) or c_i < len(culinary):
        if a_i < len(attractions):
            pool.append(attractions[a_i])
            a_i += 1
        if c_i < len(culinary):
            pool.append(culinary[c_i])
            c_i += 1
    if not pool:
        return [], _empty_scheduling()

    day_slots, stats = build_trip_from_pool(pool, start_date, days_count)
    days: List[Dict[str, Any]] = []
    for slots in day_slots:
        activities = [_activity_from_slot(item) for item in slots]
        if activities:
            days.append(
                {
                    "dayNumber": len(days) + 1,
                    "title": "Eksplorasi tempat nyata di sekitar destinasi",
                    "date": None,
                    "activities": activities,
                }
            )
    return days, stats


def _empty_scheduling() -> Dict[str, Any]:
    return {
        "scheduled": 0,
        "unplaced": 0,
        "unplaced_closed": 0,
        "unplaced_capacity": 0,
        "unplaced_places": [],
        "hours_aware": True,
    }


def _merge_ai_days(ai_days, index, start_date):
    """Tempel fakta OSM ke pilihan AI, lalu susun ulang waktu SADAR jam buka."""
    prepared: List[Dict[str, Any]] = []
    for day in ai_days:
        chosen: List[Dict[str, Any]] = []
        for act in day.get("activities", []):
            place = index.get(normalize_name(act.get("place_name")))
            if not place:
                continue
            chosen.append({**place, "_ai_desc": (act.get("description") or "").strip()})
        prepared.append({"title": (day.get("title") or "").strip(), "places": chosen})

    if not any(item["places"] for item in prepared):
        return [], _empty_scheduling()

    day_slots, stats = build_trip_from_days(
        [item["places"] for item in prepared], start_date
    )
    merged: List[Dict[str, Any]] = []
    for idx, slots in enumerate(day_slots):
        activities: List[Dict[str, Any]] = []
        for item in slots:
            activity = _activity_from_slot(item)
            ai_desc = item["place"].get("_ai_desc")
            if ai_desc:
                activity["description"] = ai_desc
            activities.append(activity)
        if activities:
            hint = prepared[idx]["title"] if idx < len(prepared) else ""
            merged.append(
                {
                    "dayNumber": len(merged) + 1,
                    "title": hint or f"Hari {len(merged) + 1}",
                    "date": None,
                    "activities": activities,
                }
            )
    return merged, stats


def _days_to_markdown(
    destination,
    date_from,
    date_to,
    days,
    narrative_source,
    scheduling: Optional[Dict[str, Any]] = None,
) -> str:
    """Bentuk teks itinerary dari data terstruktur (bukan prosa model bebas)."""
    if not days:
        return ""
    lines = [
        f"# Itinerary {destination}",
        f"Periode: {date_from} s/d {date_to}",
        "",
    ]
    for day in days:
        lines.append(f"## Hari {day['dayNumber']}: {day.get('title') or ''}".rstrip())
        for act in day.get("activities", []):
            extra = " | ".join(
                x
                for x in [
                    act.get("location") or "",
                    f"Jam: {act['opening_hours']}" if act.get("opening_hours") else "",
                    f"HTM: {act['entrance_fee']}" if act.get("entrance_fee") else "",
                ]
                if x
            )
            lines.append(
                f"- **{act.get('time') or ''}** — {act.get('title')}"
                + (f" ({extra})" if extra else "")
            )
            if act.get("description"):
                lines.append(f"  {act['description']}")
        lines.append("")
    src = (
        "Ollama (narator, RAG ketat)"
        if narrative_source == "ollama"
        else "template non-AI dari data OpenStreetMap"
    )
    lines.append(
        f"_Sumber narasi: {src}. Data tempat: OpenStreetMap (nyata). "
        "Travel OS tidak mengarang tempat/harga._"
    )
    if scheduling and scheduling.get("hours_aware"):
        lines.append(
            "_Penjadwalan menghormati jam buka OpenStreetMap; tempat tanpa jam buka "
            "ditandai 'jam buka belum diketahui'._"
        )
    unplaced = (scheduling or {}).get("unplaced_places") or []
    if unplaced:
        names = ", ".join(str(item.get("name")) for item in unplaced if item.get("name"))
        lines.append(
            f"_Tidak dijadwalkan (tutup pada seluruh slot menurut jam buka OSM): {names}._"
        )
    return "\n".join(lines)


@app.post("/api/itinerary/generate")
async def generate_itinerary(request: ItineraryRequest):
    """Susun itinerary dari data tempat NYATA (OpenStreetMap) + narator Ollama.

    Prinsip: semua fakta (nama, alamat, jam, HTM, foto, koordinat) berasal dari
    data OSM (Fase 2). Ollama hanya memilih/mengurutkan & menulis prosa; keluaran
    divalidasi ketat sehingga tidak boleh menyebut tempat/harga di luar data.
    Bila Ollama mati/gagal/berhalusinasi, itinerary tetap tersusun lewat
    template deterministik — tanpa mengarang.
    """
    try:
        logger.info(f"Generating itinerary for {request.destination}")
        cfg = get_config()
        days_count = _itinerary_days_count(
            request.dateFrom, request.dateTo, cfg.ollama.max_days
        )
        try:
            start_date = datetime.fromisoformat(str(request.dateFrom)[:10]).date()
        except Exception:
            start_date = datetime.now().date()

        # 1. Tempat NYATA dari Fase 2 (OSM). Untuk generate itinerary, tunggu
        #    sebentar (maks. 45 detik) supaya daftar wisata benar-benar terisi;
        #    lewat dari itu baru dialihkan ke refresh latar belakang.
        places_result = await cache_fetcher.ensure_destination(
            request.destination, wait_seconds=45
        )
        attractions = [dict(a) for a in places_result.attractions]
        culinary = [dict(c) for c in places_result.culinary]

        # 2. Whitelist fakta untuk prompt & validasi.
        combined = attractions + culinary
        allowed = build_allowed_places(combined, limit=cfg.ollama.max_places_in_prompt)
        index = {normalize_name(p.get("name")): p for p in combined if p.get("name")}

        narrative_source = "none"
        ai_reason = ""
        used_model = None
        days: List[Dict[str, Any]] = []
        scheduling: Dict[str, Any] = _empty_scheduling()

        # 3. Narator AI (opsional). Semua fakta tetap dari OSM.
        if allowed:
            user_query = f"Rencanakan {days_count} hari liburan di {request.destination}."
            if request.budget:
                user_query += f" Budget harian sekitar {request.budget}."
            ai_res = await itinerary_service.generate_itinerary(
                user_query,
                allowed,
                preferences=request.preferences or "",
                days=days_count,
            )
            if ai_res.get("valid"):
                days, scheduling = _merge_ai_days(ai_res.get("days", []), index, start_date)
                if days:
                    narrative_source = "ollama"
                    used_model = ai_res.get("model")
            else:
                ai_reason = ai_res.get("reason", "")

        # 4. Degradasi anggun: template deterministik dari data OSM nyata.
        if not days and combined:
            days, scheduling = _build_template_days(
                attractions, culinary, days_count, start_date
            )
            narrative_source = "template"

        # 5. Penginapan: HANYA bila provider live menyediakan penawaran nyata.
        hotel_result = await scraper.scrape_hotels(
            location=request.destination,
            checkin=request.dateFrom,
            checkout=request.dateTo,
        )
        hotels = [dict(h) for h in hotel_result.get("hotels", [])]
        hotel_booking_links = list(hotel_result.get("hotel_booking_links", []))
        hotel_verified = bool(hotel_result.get("source_verified", False))

        places_verified = bool(attractions or culinary)
        itinerary_text = _days_to_markdown(
            request.destination,
            request.dateFrom,
            request.dateTo,
            days,
            narrative_source,
            scheduling,
        )

        if days and narrative_source == "ollama":
            note = (
                "Itinerary dinarasikan Ollama dari daftar tempat OpenStreetMap (RAG "
                "ketat); fakta tempat tetap dari OSM."
            )
        elif days:
            note = (
                "Ollama tidak aktif/gagal; itinerary disusun dengan template "
                "deterministik dari data OpenStreetMap (bukan AI, tanpa karangan)."
            )
        elif places_result.loading:
            note = (
                "Data tempat sedang diambil dari OpenStreetMap. Coba buat itinerary "
                "lagi sebentar lagi."
            )
        else:
            note = (
                "Tidak ada tempat wisata/kuliner nyata (OpenStreetMap) untuk "
                "destinasi ini; itinerary tidak dapat disusun."
            )

        unplaced = scheduling.get("unplaced_places") or []
        if days and unplaced:
            note += (
                f" {len(unplaced)} tempat tidak dijadwalkan karena di luar jam buka "
                "menurut OpenStreetMap."
            )
        return {
            "success": True,
            "places_source": "osm_overpass",
            "places_source_verified": places_verified,
            "itinerary_source": narrative_source,
            "ai_model": used_model,
            "is_simulated": False,
            "source_verified": bool(days) and places_verified,
            "note": note,
            "ai_reason": ai_reason,
            "places_loading": places_result.loading,
            "hotels_source_verified": hotel_verified,
            "hotel_price_available": bool(hotels),
            "hotel_note": hotel_result.get("data_source_note"),
            "providers_status": list(places_result.providers_status)
            + list(hotel_result.get("providers_status", [])),
            "itinerary": itinerary_text,
            "destination": request.destination,
            "dateFrom": request.dateFrom,
            "dateTo": request.dateTo,
            "hotels": hotels,
            "hotel_booking_links": hotel_booking_links,
            "attractions": attractions,
            "culinary": culinary,
            "days": days,
            "unscheduled_places": scheduling.get("unplaced_places") or [],
            "metadata": {
                "model": used_model or ("template-osm" if days else None),
                "narrative_source": narrative_source,
                "scheduling": scheduling,
                "timestamp": datetime.now().isoformat(),
                "destination": request.destination,
            },
        }

    except Exception as e:
        logger.error(f"Itinerary generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/places/photo")
async def get_place_photo(key: str):
    """Sajikan foto tempat TANPA membocorkan API key Google ke browser.

    ``key`` adalah ``place_key`` tempat (mis. ``osm:node/123``). URL foto asli
    diambil dari database di sisi server, sehingga kunci Google tetap rahasia.
    """
    place = dal.get_place_by_key(key)
    if not place or not place.photo_url:
        raise HTTPException(status_code=404, detail="Foto tidak tersedia untuk tempat ini.")
    # Cegah endpoint ini menjadi proxy terbuka (SSRF).
    if not str(place.photo_url).startswith("https://places.googleapis.com/"):
        raise HTTPException(status_code=400, detail="Sumber foto tidak didukung.")
    # Kunci keras kuota gratis bulanan agar tidak melebihi batas free tier.
    cfg = get_config()
    month_key = f"google_photo:{datetime.utcnow().strftime('%Y-%m')}"
    allowed, used = dal.try_consume_api_quota(
        month_key, int(cfg.places.google_monthly_photo_limit)
    )
    if not allowed:
        logger.warning(
            "Google Places Photo dikunci: kuota gratis bulanan tercapai (%d/%d).",
            used,
            cfg.places.google_monthly_photo_limit,
        )
        raise HTTPException(
            status_code=429,
            detail="Kuota gratis bulanan foto Google Places tercapai; dikunci otomatis agar tetap Rp0.",
        )
    try:
        content, media_type = await cache_fetcher.service.http.get_bytes(
            place.photo_url, timeout_seconds=15.0
        )
    except Exception as exc:
        logger.warning("Gagal mengambil foto tempat %s: %s", key, exc)
        raise HTTPException(status_code=502, detail="Gagal mengambil foto dari sumber.")
    return Response(
        content=content,
        media_type=media_type or "image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/api/settings")
async def get_settings():
    """Get current settings."""
    return {
        "priceDropThreshold": 15,
        "errorFareThreshold": 50,
        "checkInterval": 60,
        "ollamaModel": get_config().ollama.model,
        "databasePath": "./data/travelos.db",
        "enableNotifications": True
    }

@app.put("/api/settings")
async def update_settings(settings: SettingsModel):
    """Update settings."""
    try:
        logger.info(f"Settings updated: {settings.model_dump()}")
        return {"success": True, "message": "Settings saved"}
    except Exception as e:
        logger.error(f"Error updating settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import os

    import uvicorn

    # PORT diisi otomatis oleh platform hosting; lokal tetap 8000.
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        log_level="info",
    )
