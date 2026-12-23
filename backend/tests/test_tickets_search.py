"""Pengujian jalur GET /api/tickets/search dan generator katalog eksplisit.

Perilaku baru yang diuji:
- Tanpa provider live: respons KOSONG + tautan resmi, bertanda ``no_live_provider``.
- Label ``live_external`` hanya muncul bila provider benar-benar terverifikasi.
- Kegagalan provider tidak pernah bocor sebagai 500 atau memunculkan data karangan.
"""

import asyncio
import importlib
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.config import AppConfig, ProviderConfig
from src.providers.registry import build_providers
from src.scraper.orchestrator import ScraperOrchestrator

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def main_module(tmp_path_factory):
    """Impor ``main`` dengan cwd sementara.

    ``DatabaseConnection`` dan ``EncryptionManager`` memakai path relatif
    (``data/travelos.db`` / ``data/.key``), jadi cwd dipindahkan ke folder
    sementara selama import agar berkas data asli di ``backend/data`` tidak
    tersentuh. Koneksi DB sudah terbentuk pada saat import, sehingga cwd aman
    dikembalikan setelahnya.
    """
    runtime_dir = tmp_path_factory.mktemp("backend_runtime")
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    previous_cwd = os.getcwd()
    os.chdir(runtime_dir)
    try:
        return importlib.import_module("src.main")
    finally:
        os.chdir(previous_cwd)


@pytest.fixture
def client(main_module):
    return TestClient(main_module.app)


@pytest.fixture
def no_ticket_provider(main_module, monkeypatch):
    """Paksa skenario 'tanpa provider tiket live'.

    Kredensial dari ``backend/.env`` dinetralkan agar hasil tes tidak
    bergantung pada env pengembang (mis. token Travelpayouts yang terisi).
    """
    monkeypatch.setattr(
        main_module.scraper,
        "providers",
        build_providers(AppConfig(providers=ProviderConfig())),
    )


@pytest.fixture
def fake_scrape_ok():
    """Stub jalur data live: hanya dipakai bila sumber eksternal terverifikasi."""

    def _factory(trains, flights, **extra):
        async def _scrape(**kwargs):
            payload = {
                "trains": trains,
                "flights": flights,
                "all_sorted_by_price": list(trains) + list(flights),
                "comparison_summary": {"has_train": bool(trains)},
                "total_count": len(trains) + len(flights),
                "booking_links": [],
                "providers_status": [],
                "scrape_success": True,
                "scrape_error": None,
                "external_source_attempted": True,
                "external_source_verified": True,
            }
            payload.update(extra)
            return payload

        return _scrape

    return _factory


class TestScraperFallbackHelper:
    """Katalog lokal hanya dipakai generator eksplisit, bukan endpoint."""

    def test_generate_fallback_tickets_attribute_exists(self):
        orchestrator = ScraperOrchestrator()
        assert hasattr(orchestrator, "generate_fallback_tickets")

    def test_generate_fallback_tickets_returns_results(self):
        orchestrator = ScraperOrchestrator()
        result = orchestrator.generate_fallback_tickets(
            origin="Jakarta",
            destination="Yogyakarta",
            date="2026-10-20",
            transport_type="all",
        )

        assert result["trains"], "koridor Jakarta-Yogyakarta seharusnya punya opsi kereta"
        assert result["flights"], "generator pesawat selalu menghasilkan opsi"
        assert result["total_count"] == len(result["trains"]) + len(result["flights"])
        assert set(result) == {"trains", "flights", "all_sorted_by_price", "total_count"}

    def test_generate_fallback_tickets_respects_transport_type(self):
        orchestrator = ScraperOrchestrator()
        result = orchestrator.generate_fallback_tickets(
            origin="Jakarta",
            destination="Yogyakarta",
            date="2026-10-20",
            transport_type="flight",
        )

        assert result["trains"] == []
        assert result["flights"]

    def test_provider_failure_is_reported_not_faked(self):
        orchestrator = ScraperOrchestrator()

        def _boom(**kwargs):
            raise RuntimeError("provider down")

        orchestrator.providers[0].search = _boom  # type: ignore[assignment]

        result = asyncio.run(
            orchestrator.scrape_transportation(
                origin="Jakarta", destination="Yogyakarta", date="2026-10-20"
            )
        )

        assert result["trains"] == []
        assert result["flights"] == []
        assert result["external_source_verified"] is False
        assert result["data_source"] == "no_live_provider"
        assert any(status["ok"] is False for status in result["providers_status"])

    def test_no_provider_returns_booking_links(self):
        orchestrator = ScraperOrchestrator(
            config=AppConfig(providers=ProviderConfig())
        )  # kredensial dinetralkan (tidak bergantung .env)
        result = asyncio.run(
            orchestrator.scrape_transportation(
                origin="Jakarta", destination="Yogyakarta", date="2026-10-20"
            )
        )

        assert result["trains"] == []
        assert result["flights"] == []
        assert result["external_source_verified"] is False
        assert result["data_source"] == "no_live_provider"
        assert result["booking_links"]


class TestTicketsSearchSuccessPath:
    def test_missing_destination_returns_400(self, client):
        response = client.get("/api/tickets/search", params={"destination": ""})
        assert response.status_code == 400

    def test_without_provider_returns_empty_with_links(self, client, no_ticket_provider):
        """Tidak ada provider live -> respons kosong + tautan resmi, bukan karangan."""
        response = client.get(
            "/api/tickets/search",
            params={
                "origin": "Jakarta",
                "destination": "Yogyakarta",
                "date": "2026-10-20",
                "transport_type": "all",
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["fallback"] is True
        assert body["live"] is False
        assert body["data_source"] == "no_live_provider"
        assert body["is_simulated"] is False
        assert body["source_verified"] is False
        assert body["trains"] == []
        assert body["flights"] == []
        assert body["booking_links"]
        # Tempat dari cache tetap disertakan walau tidak ada tiket live.
        assert "attractions" in body and "culinary" in body

    def test_places_are_included_when_no_live_ticket_provider(
        self, client, no_ticket_provider, main_module, monkeypatch
    ):
        """Wisata/kuliner nyata dari cache tidak hilang hanya karena tiket kosong."""
        places = [{"name": "Museum Konferensi Asia Afrika", "category": "attraction"}]
        food = [{"name": "Warung Nasi Ibu Imas", "category": "culinary"}]
        monkeypatch.setattr(
            main_module,
            "cache_fetcher",
            _StubCacheFetcher(_StubPlacesResult(attractions=places, culinary=food)),
        )

        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Bandung", "transport_type": "all"},
        )

        assert response.status_code == 200
        body = response.json()
        # Provenance tiket tetap jujur: tidak live.
        assert body["live"] is False
        assert body["data_source"] == "no_live_provider"
        # Tempat OSM tetap disajikan.
        assert body["attractions"] == places
        assert body["culinary"] == food
        assert body["places"]["data_source"] == "osm_overpass"
        assert body["places"]["source_verified"] is True
        assert body["places"]["attraction_count"] == 1
        assert body["places"]["culinary_count"] == 1

    def test_verified_external_source_is_labelled_live(
        self, client, fake_scrape_ok, monkeypatch, main_module
    ):
        """Label live hanya muncul setelah sumber eksternal benar-benar terverifikasi."""
        monkeypatch.setattr(
            main_module.scraper,
            "scrape_transportation",
            fake_scrape_ok(trains=[{"price": 200000}], flights=[]),
        )

        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["fallback"] is False
        assert body["live"] is True
        assert body["data_source"] == "live_external"
        assert body["is_simulated"] is False
        assert body["source_verified"] is True
        assert body["total_count"] == 1

    def test_unverified_stub_is_never_labelled_live(
        self, client, fake_scrape_ok, monkeypatch, main_module
    ):
        """Hasil yang dipalsukan 'scrape_success' tetap tidak boleh live."""
        monkeypatch.setattr(
            main_module.scraper,
            "scrape_transportation",
            fake_scrape_ok(
                trains=[{"price": 200000}],
                flights=[],
                external_source_verified=False,
                external_source_attempted=False,
                scrape_success=False,
            ),
        )

        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        )

        body = response.json()
        assert body["data_source"] == "no_live_provider"
        assert body["source_verified"] is False


class TestTicketsSearchScrapeFailure:
    def test_marked_scrape_failure_returns_empty_not_fake(
        self, client, main_module, monkeypatch
    ):
        async def _failed_scrape(**kwargs):
            return {
                "trains": [],
                "flights": [],
                "all_sorted_by_price": [],
                "comparison_summary": {},
                "total_count": 0,
                "booking_links": [{"ota": "KAI Access", "booking_url": "https://booking.kai.id/"}],
                "providers_status": [],
                "scrape_success": False,
                "scrape_error": "provider down",
                "external_source_verified": False,
            }

        monkeypatch.setattr(main_module.scraper, "scrape_transportation", _failed_scrape)

        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["fallback"] is True
        assert body["data_source"] == "no_live_provider"
        assert body["trains"] == []
        assert body["booking_links"]

    def test_exception_during_scrape_returns_empty_gracefully(
        self, client, main_module, monkeypatch
    ):
        async def _raise(**kwargs):
            raise RuntimeError("scraping exploded")

        monkeypatch.setattr(main_module.scraper, "scrape_transportation", _raise)

        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["fallback"] is True
        assert body["trains"] == []
        assert body["flights"] == []
        assert body["total_count"] == 0
        # detail exception internal tidak boleh bocor ke klien
        assert "scraping exploded" not in str(body)


# --------------------------------------------------------------------------
# /api/search: provenance tiket TIDAK boleh tercampur dengan provenance tempat
# --------------------------------------------------------------------------


class _StubPlacesResult:
    def __init__(self, attractions=None, culinary=None, loading=False, note="stub", lodging=None):
        self.attractions = attractions or []
        self.culinary = culinary or []
        self.lodging = lodging or []
        self.loading = loading
        self.is_stale = False
        self.note = note
        self.source_verified = bool(self.attractions or self.culinary or self.lodging)


class _StubCacheFetcher:
    def __init__(self, result):
        self._result = result

    async def ensure_destination(self, destination, categories=None, wait_seconds=0.0):
        self.categories = categories
        return self._result

    def get_detailed_recommendations(self, destination):
        return {
            "attractions": self._result.attractions,
            "culinary": self._result.culinary,
        }

    def get_cached_venues(self, destination):
        return self._result.attractions + self._result.culinary

    def snapshot(self, destination):
        return self._result


class TestSearchProvenanceSeparation:
    def _patch_scrapers(self, main_module, monkeypatch, fake_scrape_ok):
        monkeypatch.setattr(
            main_module.scraper,
            "scrape_transportation",
            fake_scrape_ok(trains=[], flights=[], external_source_verified=False),
        )

        async def _hotels(**kwargs):
            return {"hotels": [], "source_verified": False, "providers_status": []}

        monkeypatch.setattr(main_module.scraper, "scrape_hotels", _hotels)

        # TestClient menjalankan app di thread lain, sedangkan koneksi SQLite
        # dibuat di thread import. Untuk menguji kontrak respons saja, tulis DB
        # dinetralkan (perilaku produksi tidak berubah).
        monkeypatch.setattr(main_module.dal, "create_search", lambda search: "stub-search-id")
        monkeypatch.setattr(main_module.dal, "create_price", lambda price: None)

    def test_osm_places_do_not_make_tickets_look_live(
        self, client, main_module, monkeypatch, fake_scrape_ok
    ):
        self._patch_scrapers(main_module, monkeypatch, fake_scrape_ok)
        places = [
            {"name": "Candi Prambanan", "source_verified": True, "is_simulated": False}
        ]
        monkeypatch.setattr(
            main_module,
            "cache_fetcher",
            _StubCacheFetcher(_StubPlacesResult(attractions=places)),
        )

        response = client.post(
            "/api/search",
            json={
                "origin": "Jakarta",
                "destination": "Yogyakarta",
                "dateFrom": "2026-11-01",
                "dateTo": "2026-11-03",
                "transportType": "all",
            },
        )

        assert response.status_code == 200
        body = response.json()
        # Provenance TIKET: tetap tidak live walau ada tempat OSM yang nyata.
        assert body["data_source"] == "no_live_provider"
        assert body["source_verified"] is False
        assert body["is_simulated"] is False
        assert body["live"] is False
        # Provenance TEMPAT dipisah dan jujur.
        assert body["places"]["data_source"] == "osm_overpass"
        assert body["places"]["source_verified"] is True
        assert body["places"]["is_simulated"] is False
        assert body["places"]["attraction_count"] == 1
        assert body["attractions"][0]["name"] == "Candi Prambanan"

    def test_osm_lodging_is_separate_from_hotel_rates(
        self, client, main_module, monkeypatch, fake_scrape_ok
    ):
        self._patch_scrapers(main_module, monkeypatch, fake_scrape_ok)
        lodging = [{"name": "Penginapan uji", "coordinates": "-6.2,106.8"}]
        fetcher = _StubCacheFetcher(_StubPlacesResult(lodging=lodging))
        monkeypatch.setattr(main_module, "cache_fetcher", fetcher)

        response = client.post("/api/search", json={
            "origin": "Bandung",
            "destination": "Jakarta",
            "dateFrom": "2026-11-01",
            "dateTo": "2026-11-03",
        })

        assert response.status_code == 200
        body = response.json()
        assert "lodging" in fetcher.categories
        assert body["lodging"] == lodging
        assert body["hotels"] == []
        assert body["hotel_price_available"] is False
        assert body["places"]["source_verified"] is True
        assert body["source_verified"] is False

    def test_places_loading_is_surfaced_honestly(
        self, client, main_module, monkeypatch, fake_scrape_ok
    ):
        self._patch_scrapers(main_module, monkeypatch, fake_scrape_ok)
        monkeypatch.setattr(
            main_module,
            "cache_fetcher",
            _StubCacheFetcher(
                _StubPlacesResult(loading=True, note="sedang diambil dari OSM")
            ),
        )

        response = client.post(
            "/api/search",
            json={
                "origin": "Jakarta",
                "destination": "Bandung",
                "dateFrom": "2026-11-01",
                "dateTo": "2026-11-03",
                "transportType": "all",
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["places"]["loading"] is True
        assert body["places"]["data_source"] is None
        assert body["places"]["note"] == "sedang diambil dari OSM"
        assert body["attractions"] == []
        assert body["culinary"] == []
        # Tetap bukan simulasi dan tetap tidak mengklaim live.
        assert body["is_simulated"] is False
        assert body["data_source"] == "no_live_provider"
