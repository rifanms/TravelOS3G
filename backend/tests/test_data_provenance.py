"""Pengujian transparansi sumber data (provenance).

Prinsip baru:
- ``live_external`` hanya muncul bila ada penawaran nyata dari provider.
- Bila tidak ada provider live, respons bertanda ``no_live_provider`` dengan
  data KOSONG (bukan simulasi, bukan karangan).
- Katalog lokal hanya dipakai generator eksplisit, selalu bertanda simulasi.
- Tempat wisata/kuliner nyata (OSM) bertanda ``source_verified=True``.
"""

import asyncio
import importlib
import os
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from src.config import AppConfig, ProviderConfig
from src.offline_cache.fetcher import OfflineCacheFetcher
from src.providers.registry import build_providers
from src.scraper.orchestrator import ScraperOrchestrator
from src.database.models import Place

BACKEND_ROOT = Path(__file__).resolve().parents[1]

LIVE_SOURCE = "live_external"
NO_PROVIDER_SOURCE = "no_live_provider"
SIMULATION_SOURCES = {"local_catalog", "nextjs_local_engine"}


@pytest.fixture(scope="module")
def main_module(tmp_path_factory):
    """Impor ``main`` dengan cwd sementara (lihat test_tickets_search.py)."""
    runtime_dir = tmp_path_factory.mktemp("backend_runtime_provenance")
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
def no_db_side_effects(monkeypatch, main_module):
    """Isolasi tes dari SQLite lintas-thread TestClient & dari jaringan."""
    monkeypatch.setattr(main_module.dal, "create_search", lambda *a, **k: 1)
    monkeypatch.setattr(main_module.dal, "create_price", lambda *a, **k: 1)
    monkeypatch.setattr(main_module.cache_fetcher, "is_cache_fresh", lambda d: True)
    monkeypatch.setattr(main_module.cache_fetcher, "get_cached_venues", lambda d: [])
    monkeypatch.setattr(
        main_module.cache_fetcher,
        "get_detailed_recommendations",
        lambda d: {"attractions": [], "culinary": []},
    )
    return main_module


def assert_not_live(item, context):
    assert item.get("data_source") != LIVE_SOURCE, f"{context}: tidak boleh berlabel live"


# --------------------------------------------------------------------------
# Tidak ada provider live -> kosong & jujur (bukan simulasi)
# --------------------------------------------------------------------------


class TestNoLiveProviderIsHonest:
    def test_tickets_search_without_provider_is_empty_with_links(
        self, client, no_ticket_provider
    ):
        response = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["fallback"] is True
        assert body["live"] is False
        assert body["data_source"] == NO_PROVIDER_SOURCE
        assert body["source_verified"] is False
        assert body["is_simulated"] is False
        assert body["trains"] == []
        assert body["flights"] == []
        assert body["total_count"] == 0
        assert body["booking_links"], "harus menyediakan tautan resmi"
        assert_not_live(body, "respons /api/tickets/search")

    def test_search_endpoint_without_provider_is_honest(
        self, client, no_db_side_effects, no_ticket_provider
    ):
        response = client.post(
            "/api/search",
            json={
                "origin": "Jakarta",
                "destination": "Yogyakarta",
                "dateFrom": "2026-10-20",
                "dateTo": "2026-10-22",
                "transportType": "all",
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data_source"] != LIVE_SOURCE
        assert body["source_verified"] is False
        assert body["is_simulated"] is False
        assert body["trains"] == []
        assert body["hotels"] == []
        assert_not_live(body, "respons /api/search")

    def test_no_endpoint_emits_live_label_without_provider(
        self, client, no_db_side_effects, no_ticket_provider
    ):
        search = client.post(
            "/api/search",
            json={
                "origin": "Jakarta",
                "destination": "Yogyakarta",
                "dateFrom": "2026-10-20",
                "dateTo": "2026-10-22",
            },
        ).json()
        tickets = client.get(
            "/api/tickets/search",
            params={"origin": "Jakarta", "destination": "Yogyakarta"},
        ).json()

        assert search["data_source"] != LIVE_SOURCE
        assert search["source_verified"] is False
        assert tickets["data_source"] != LIVE_SOURCE
        assert tickets["source_verified"] is False

    def test_providers_health_endpoint_reports_status(self, client):
        response = client.get("/api/providers/health")
        assert response.status_code == 200
        body = response.json()
        names = {p["name"] for p in body["providers"]}
        assert "travelpayouts_flights" in names
        assert "deep_link_train" in names
        assert body["places"]["source"] == "osm_overpass"


# --------------------------------------------------------------------------
# Katalog lokal tetap ditandai simulasi (generator eksplisit)
# --------------------------------------------------------------------------


class TestLocalCatalogGeneratorStillMarked:
    def test_generated_train_and_flight_items_are_marked(self):
        orchestrator = ScraperOrchestrator()
        result = orchestrator.generate_fallback_tickets(
            origin="Jakarta",
            destination="Yogyakarta",
            date="2026-10-20",
            transport_type="all",
        )

        assert result["trains"]
        assert result["flights"]
        for item in result["trains"] + result["flights"]:
            assert item["is_simulated"] is True
            assert item["source_verified"] is False
            assert item["data_source"] in SIMULATION_SOURCES

    def test_search_transport_result_is_marked(self):
        service = ScraperOrchestrator().transport_service
        result = service.search_transport(
            origin="Jakarta", destination="Yogyakarta", date="2026-10-20"
        )

        assert result["data_source"] == "local_catalog"
        assert result["is_simulated"] is True
        assert result["source_verified"] is False


# --------------------------------------------------------------------------
# Tempat OSM: data nyata, bukan simulasi
# --------------------------------------------------------------------------


class TestPlacesProvenance:
    def _place(self, category="attraction", name="Candi Prambanan"):
        return Place(
            place_key=f"osm:node/{name}",
            destination_norm="yogyakarta",
            category=category,
            name=name,
            description="tourism: attraction",
            lat=-7.79,
            lon=110.36,
        )

    def test_cached_places_are_labelled_as_real_osm(self):
        dal = Mock()
        dal.get_places.return_value = [self._place()]

        venues = OfflineCacheFetcher(dal).get_cached_venues("Yogyakarta")

        assert venues
        for item in venues:
            assert item["data_source"] == "osm_overpass"
            assert item["source_verified"] is True
            assert item["is_simulated"] is False

    def test_empty_cache_returns_nothing_not_catalog(self):
        dal = Mock()
        dal.get_places.return_value = []

        fetcher = OfflineCacheFetcher(dal)
        assert fetcher.get_cached_venues("Yogyakarta") == []
        assert fetcher.get_detailed_recommendations("Yogyakarta") == {
            "attractions": [],
            "culinary": [],
        }

    def test_detailed_recommendations_split_by_category(self):
        dal = Mock()
        dal.get_places.return_value = [
            self._place("attraction", "Candi Prambanan"),
            self._place("culinary", "Gudeg Yu Djum"),
        ]

        recs = OfflineCacheFetcher(dal).get_detailed_recommendations("Yogyakarta")

        assert [a["name"] for a in recs["attractions"]] == ["Candi Prambanan"]
        assert [c["name"] for c in recs["culinary"]] == ["Gudeg Yu Djum"]


# --------------------------------------------------------------------------
# build_provenance
# --------------------------------------------------------------------------


class TestLiveLabelRequiresVerification:
    def test_build_provenance_gates_live_label(self, main_module):
        no_provider = main_module.build_provenance(False)
        assert no_provider["data_source"] == NO_PROVIDER_SOURCE
        assert no_provider["is_simulated"] is False
        assert no_provider["source_verified"] is False

        live = main_module.build_provenance(True)
        assert live["data_source"] == LIVE_SOURCE
        assert live["is_simulated"] is False
        assert live["source_verified"] is True


# --------------------------------------------------------------------------
# Kegagalan provider tidak menghasilkan klaim
# --------------------------------------------------------------------------


class TestProviderFailureMakesNoVerifiedClaims:
    def test_failure_returns_no_prices_or_seats(self):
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
        assert result["all_sorted_by_price"] == []
        assert result["external_source_verified"] is False
        for item in result["trains"] + result["flights"]:
            assert "price" not in item
            assert "available_seats" not in item
