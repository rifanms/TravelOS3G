"""Pengujian provider tiket (Fase 1).

Fokus: parsing respons nyata (dari fixture), label kepercayaan yang jujur,
dan agregasi orkestrator yang tidak pernah mengarang data.
"""

import asyncio
from typing import Any, Dict, List, Optional

import pytest

from src.config import AppConfig, ProviderConfig
from src.providers.base import (
    CONFIDENCE_INDICATIVE,
    CONFIDENCE_LINK_ONLY,
    KIND_FLIGHT,
    KIND_TRAIN,
    Offer,
    ProviderError,
    TicketProvider,
)
from src.providers.iata import resolve_iata
from src.providers.registry import build_providers
from src.providers.travelpayouts_flights import TravelpayoutsFlightsProvider
from src.scraper.orchestrator import ScraperOrchestrator


# --------------------------------------------------------------------------
# Stub
# --------------------------------------------------------------------------


class StubFx:
    """Konverter mata uang palsu (tanpa jaringan)."""

    def __init__(self, rate: float = 16000.0, estimate: bool = False):
        self.rate = rate
        self.estimate = estimate

    def to_idr(self, amount, currency):
        if amount is None:
            return None, False
        if (currency or "IDR").upper() == "IDR":
            return float(amount), False
        return float(amount) * self.rate, self.estimate


class StubHttp:
    def __init__(self, responses: Optional[List[Any]] = None, error: Optional[Exception] = None):
        self.responses = list(responses or [])
        self.error = error
        self.calls: List[tuple] = []

    async def get_json(self, url, params=None, headers=None, **kwargs):
        self.calls.append((url, dict(params or {})))
        if self.error is not None:
            raise self.error
        if not self.responses:
            return {}
        return self.responses.pop(0)

    async def post_form_json(self, url, data=None, headers=None, **kwargs):
        return {}

    async def post_json(self, url, json_body=None, headers=None, **kwargs):
        return {}


class FakeProvider(TicketProvider):
    name = "fake_provider"
    kind = KIND_FLIGHT

    def __init__(self, offers: Optional[List[Offer]] = None, error: Optional[Exception] = None):
        super().__init__(None)
        self._offers = offers or []
        self._error = error

    def is_configured(self) -> bool:
        return True

    async def search(self, **kwargs) -> List[Offer]:
        if self._error is not None:
            raise self._error
        return list(self._offers)


def _config_with_token() -> AppConfig:
    return AppConfig(
        providers=ProviderConfig(
            travelpayouts_token="test-token",
            target_currency="IDR",
        )
    )


PRICES_FOR_DATES = {
    "success": True,
    "currency": "idr",
    "data": [
        {
            "origin": "CGK",
            "destination": "YIA",
            "price": 750000,
            "airline": "JT",
            "flight_number": 28,
            "departure_at": "2026-11-01T07:30:00+07:00",
            "transfers": 0,
            "link": "/search/CGK0111YIA1?t=1",
        }
    ],
}

CHEAP_USD = {
    "success": True,
    "currency": "usd",
    "data": {
        "YIA": {
            "0": {
                "price": 50,
                "airline": "GA",
                "flight_number": 408,
                "departure_at": "2026-11-01T08:15:00+07:00",
                "number_of_changes": 0,
                "link": "/search/CGK0111YIA2?t=2",
            }
        }
    },
}


# --------------------------------------------------------------------------
# IATA
# --------------------------------------------------------------------------


class TestIataResolution:
    def test_known_cities(self):
        assert resolve_iata("Jakarta") == "CGK"
        assert resolve_iata("Yogyakarta") == "YIA"
        assert resolve_iata("jogja") == "YIA"

    def test_unknown_city_returns_none(self):
        assert resolve_iata("Atlantis") is None
        assert resolve_iata("") is None


# --------------------------------------------------------------------------
# Travelpayouts parsing
# --------------------------------------------------------------------------


class TestTravelpayoutsFlightsParsing:
    def test_prices_for_dates_shape_is_parsed_honestly(self):
        provider = TravelpayoutsFlightsProvider(
            _config_with_token().providers,
            http=StubHttp([PRICES_FOR_DATES]),
            fx=StubFx(),
        )

        offers = asyncio.run(
            provider.search(
                origin="Jakarta",
                destination="Yogyakarta",
                date="2026-11-01",
                transport_type="all",
            )
        )

        assert len(offers) == 1
        offer = offers[0]
        assert offer.price == 750000
        assert offer.confidence == CONFIDENCE_INDICATIVE
        assert offer.is_simulated is False
        assert offer.source_verified is True
        assert offer.details["departure_time"] == "07:30"
        assert offer.details["departure_date"] == "2026-11-01"
        assert offer.details["origin_airport"] == "CGK"
        assert offer.details["price_is_estimate"] is False
        # Tanggal penawaran ada di rentang pencarian -> basis jujur "requested_date".
        assert offer.details["price_basis"] == "requested_date"

        payload = offer.to_dict()
        assert payload["transport_category"] == "pesawat"
        assert payload["booking_url"].startswith("https://www.aviasales.com")

    def test_cheap_dict_shape_is_parsed_and_converted(self):
        provider = TravelpayoutsFlightsProvider(
            _config_with_token().providers,
            http=StubHttp([{}, CHEAP_USD]),  # prices_for_dates kosong -> fallback
            fx=StubFx(rate=16000.0, estimate=True),
        )

        offers = asyncio.run(
            provider.search(
                origin="Jakarta",
                destination="Yogyakarta",
                date="2026-11-01",
                transport_type="all",
            )
        )

        assert len(offers) == 1
        offer = offers[0]
        assert offer.price == 800000  # 50 USD * 16000
        assert offer.details["price_is_estimate"] is True
        assert offer.details["price_original_currency"] == "USD"
        # Cadangan "termurah sebulan": tanggal pasti BUKAN tanggal yang diminta.
        assert offer.details["price_basis"] == "cheapest_in_month"
        assert "TERMURAH" in offer.details["note"]

    def test_tanggal_di_luar_rentang_ditandai_nearby_date(self):
        payload = {
            "success": True,
            "currency": "idr",
            "data": [
                {
                    "origin": "CGK",
                    "destination": "YIA",
                    "price": 900000,
                    "airline": "JT",
                    "flight_number": 99,
                    "departure_at": "2026-11-09T07:30:00+07:00",
                    "transfers": 0,
                }
            ],
        }
        provider = TravelpayoutsFlightsProvider(
            _config_with_token().providers,
            http=StubHttp([payload]),
            fx=StubFx(),
        )

        offers = asyncio.run(
            provider.search(
                origin="Jakarta",
                destination="Yogyakarta",
                date="2026-11-01",
                date_to="2026-11-03",
                transport_type="all",
            )
        )

        assert len(offers) == 1
        assert offers[0].details["price_basis"] == "nearby_date"
        assert offers[0].details["departure_date"] == "2026-11-09"
        assert "di luar rentang" in offers[0].details["note"]

    def test_not_configured_returns_empty(self):
        provider = TravelpayoutsFlightsProvider(
            ProviderConfig(travelpayouts_token=""),
            http=StubHttp([PRICES_FOR_DATES]),
            fx=StubFx(),
        )
        assert provider.is_configured() is False
        assert asyncio.run(provider.search(origin="Jakarta", destination="Yogyakarta")) == []

    def test_unknown_city_raises_provider_error(self):
        provider = TravelpayoutsFlightsProvider(
            _config_with_token().providers, http=StubHttp([PRICES_FOR_DATES]), fx=StubFx()
        )
        with pytest.raises(ProviderError):
            asyncio.run(
                provider.search(origin="Atlantis", destination="Yogyakarta", date="2026-11-01")
            )

    def test_provider_rejection_raises(self):
        provider = TravelpayoutsFlightsProvider(
            _config_with_token().providers,
            http=StubHttp([{"success": False, "error": "invalid token"}]),
            fx=StubFx(),
        )
        with pytest.raises(ProviderError):
            asyncio.run(
                provider.search(origin="Jakarta", destination="Yogyakarta", date="2026-11-01")
            )


# --------------------------------------------------------------------------
# Registry & deep link
# --------------------------------------------------------------------------


class TestRegistry:
    def test_deep_link_is_always_configured(self):
        providers = build_providers(AppConfig())
        deep_link = [p for p in providers if p.name == "deep_link_train"]
        assert deep_link and deep_link[0].is_configured() is True

    def test_travelpayouts_not_configured_without_token(self):
        providers = build_providers(AppConfig())
        flights = [p for p in providers if p.name == "travelpayouts_flights"][0]
        assert flights.is_configured() is False

    def test_tidak_ada_provider_harga_hotel_sejak_hotellook_ditutup(self):
        """Hotellook (satu-satunya sumber harga hotel) sudah ditutup permanen."""
        providers = build_providers(AppConfig(providers=ProviderConfig(travelpayouts_token="tok")))
        names = {p.name for p in providers}
        assert "travelpayouts_hotels" not in names
        hotel = [p for p in providers if p.kind == "hotel"]
        assert [p.name for p in hotel] == ["deep_link_hotel"]
        # Tautan hotel selalu tersedia (tanpa kredensial) dan tanpa harga.
        assert hotel[0].is_configured() is True
        assert hotel[0].requires_credentials is False


# --------------------------------------------------------------------------
# Orchestrator aggregation
# --------------------------------------------------------------------------


class TestOrchestratorAggregation:
    def test_live_provider_marks_result_verified(self):
        offer = Offer(
            provider="fake_provider",
            kind=KIND_FLIGHT,
            title="JT 28",
            price=750000,
            details={"source": "fake", "price": 750000, "price_formatted": "Rp 750.000"},
        )
        orchestrator = ScraperOrchestrator(providers=[FakeProvider(offers=[offer])])

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Yogyakarta", "2026-11-01")
        )

        assert result["external_source_verified"] is True
        assert result["data_source"] == "live_external"
        assert result["source_verified"] is True
        assert result["is_simulated"] is False
        assert len(result["flights"]) == 1
        assert result["flights"][0]["is_cheapest"] is True

    def test_provider_failure_does_not_crash_and_reports_status(self):
        orchestrator = ScraperOrchestrator(
            providers=[FakeProvider(error=ProviderError("token invalid"))]
        )

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Yogyakarta", "2026-11-01")
        )

        assert result["trains"] == []
        assert result["flights"] == []
        assert result["external_source_verified"] is False
        assert result["data_source"] == "no_live_provider"
        assert result["providers_status"][0]["ok"] is False
        assert "token invalid" in result["providers_status"][0]["error"]

    def test_no_provider_yields_booking_links_not_fake_prices(self):
        # Kredensial dinetralkan eksplisit: hasil tidak bergantung pada .env.
        orchestrator = ScraperOrchestrator(config=AppConfig(providers=ProviderConfig()))

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Yogyakarta", "2026-11-01")
        )

        assert result["trains"] == []
        assert result["flights"] == []
        assert result["total_count"] == 0
        assert result["external_source_verified"] is False
        assert result["data_source"] == "no_live_provider"
        assert len(result["booking_links"]) >= 1
        for link in result["booking_links"]:
            assert link["confidence"] == CONFIDENCE_LINK_ONLY
            assert link["price"] is None

    def test_hotels_without_provider_are_empty(self):
        orchestrator = ScraperOrchestrator()
        result = asyncio.run(
            orchestrator.scrape_hotels("Yogyakarta", "2026-11-01", "2026-11-03")
        )
        assert result["hotels"] == []
        assert result["source_verified"] is False
        assert result["data_source"] == "no_live_provider"
