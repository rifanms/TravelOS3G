"""Orkestrator agregasi tiket dari provider eksternal (Fase 1).

Prinsip: **provider-first dan jujur**.

- Semua provider dijalankan paralel dengan timeout per-provider.
- Kegagalan satu provider TIDAK menggagalkan seluruh respons; statusnya
  dilaporkan di ``providers_status``.
- Bila tidak ada provider live yang aktif/gagal, hasilnya KOSONG + tautan
  resmi (``booking_links``) — bukan harga karangan.
- ``external_source_verified`` hanya ``True`` bila ada penawaran nyata
  berharga dari provider.

Katalog lokal (``generate_fallback_tickets``) dipertahankan hanya untuk
pemanggil eksplisit/uji — endpoint API tidak pernah memakainya.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Set

from ..config import get_config
from ..observability import MetricsRegistry, log_event
from ..providers.base import (
    KIND_FLIGHT,
    KIND_HOTEL,
    KIND_TRAIN,
    Offer,
    ProviderError,
    ProviderStatus,
)
from ..providers.registry import build_providers
from ..providers.resilience import (
    CircuitBreakerRegistry,
    RetryPolicy,
    run_with_retry,
)
from .transport_scrapers import (
    IndonesianTransportService,
    LOCAL_CATALOG_SOURCE,
    SIMULATION_DATA_NOTE,
)

logger = logging.getLogger(__name__)

NO_LIVE_PROVIDER_ERROR = (
    "Tidak ada provider tiket live yang aktif, atau semua provider gagal. "
    "Travel OS tidak menampilkan harga karangan."
)

NO_LIVE_PROVIDER_NOTE = (
    "Tidak ada provider tiket live yang aktif. Travel OS tidak menampilkan "
    "harga simulasi — gunakan tautan pencarian resmi di bawah untuk memeriksa "
    "harga terkini."
)

NO_HOTEL_PROVIDER_NOTE = (
    "Harga hotel tidak tersedia: API harga hotel (Hotellook) ditutup permanen "
    "pada 20 Oktober 2025 dan Travelpayouts tidak menyediakan API pengganti. "
    "Travel OS tidak menampilkan harga kamar karangan — gunakan tautan "
    "pencarian resmi untuk memeriksa tarif terkini."
)

LIVE_NOTE = (
    "Harga berasal dari provider eksternal. Perhatikan label 'confidence' tiap "
    "item: 'indicative' berarti harga indikatif (bukan ketersediaan real-time), "
    "'live' berarti real-time."
)


class ScraperOrchestrator:
    """Orkestrator agregasi tiket transportasi & penginapan."""

    def __init__(self, providers: Optional[List[Any]] = None, config: Any = None):
        self.config = config or get_config()
        self.transport_service = IndonesianTransportService()
        self.providers = (
            providers if providers is not None else build_providers(self.config)
        )
        provider_cfg = self.config.providers
        # Registry per-instance: tes tidak saling mempengaruhi state breaker.
        self.breakers = CircuitBreakerRegistry(
            failure_threshold=getattr(provider_cfg, "breaker_failure_threshold", 3),
            recovery_seconds=getattr(provider_cfg, "breaker_recovery_seconds", 60.0),
        )
        self.metrics = MetricsRegistry()

    # ------------------------------------------------------------------
    # Generator katalog lokal (eksplisit; BUKAN jalur endpoint default)
    # ------------------------------------------------------------------

    def generate_fallback_tickets(
        self,
        origin: str,
        destination: str,
        date: str,
        transport_type: str = "all",
    ) -> Dict[str, Any]:
        """Bangkitkan tiket dari katalog lokal (SIMULASI).

        Hanya untuk pemanggil eksplisit/uji. Endpoint API tidak memakai ini.
        """
        origin_clean = (origin or "").lower().strip() or "jakarta"
        dest_clean = (destination or "").lower().strip() or "yogyakarta"

        trains: List[Dict[str, Any]] = []
        flights: List[Dict[str, Any]] = []

        if transport_type in ("all", "train"):
            trains = self.transport_service._generate_train_tickets(
                origin_clean, dest_clean, date
            )

        if transport_type in ("all", "flight"):
            flights = self.transport_service._generate_flight_tickets(
                origin_clean, dest_clean, date
            )

        all_items = trains + flights
        all_items.sort(key=lambda x: x.get("price", float("inf")))

        return {
            "trains": trains,
            "flights": flights,
            "all_sorted_by_price": all_items,
            "total_count": len(all_items),
        }

    # ------------------------------------------------------------------
    # Agregasi provider
    # ------------------------------------------------------------------

    async def scrape_transportation(
        self,
        origin: str,
        destination: str,
        date: str,
        transport_type: str = "all",
        date_to: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Agregasi tiket kereta & pesawat dari provider yang aktif.

        ``date_to`` dipakai provider untuk menandai jujur apakah tanggal
        penawaran berada di dalam rentang yang diminta pengguna.
        """
        try:
            offers, statuses = await self._collect(
                kinds={KIND_TRAIN, KIND_FLIGHT},
                origin=origin,
                destination=destination,
                date=date,
                date_to=date_to or date,
                transport_type=transport_type,
            )
            return self._build_transport_result(offers, statuses)
        except Exception as exc:  # pertahanan terakhir; tidak pernah 500
            logger.error("Agregasi transport gagal total: %s", exc, exc_info=True)
            return {
                "trains": [],
                "flights": [],
                "all_sorted_by_price": [],
                "comparison_summary": {},
                "total_count": 0,
                "booking_links": [],
                "providers_status": [],
                "scrape_success": False,
                "scrape_error": str(exc),
                "external_source_attempted": False,
                "external_source_verified": False,
                "data_source": "no_live_provider",
                "is_simulated": False,
                "source_verified": False,
                "data_source_note": NO_LIVE_PROVIDER_NOTE,
            }

    async def scrape_flights(
        self, origin: str, destination: str, date: str, date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """Backward-compatible flight search."""
        res = await self.scrape_transportation(
            origin=origin,
            destination=destination,
            date=date,
            transport_type="flight",
            date_to=date_to,
        )
        statuses = res.get("providers_status", [])
        return {
            "flights": res.get("flights", []),
            "successful_scrapers": sum(1 for s in statuses if s.get("ok")),
            "failed_scrapers": sum(
                1 for s in statuses if s.get("configured") and not s.get("ok")
            ),
            "failures": [s.get("error") for s in statuses if s.get("error")],
            "providers_status": statuses,
            "data_source": res.get("data_source"),
            "is_simulated": res.get("is_simulated", False),
            "source_verified": res.get("source_verified", False),
            "external_source_verified": res.get("external_source_verified", False),
        }

    async def scrape_hotels(
        self, location: str, checkin: str, checkout: str
    ) -> Dict[str, Any]:
        """Agregasi penginapan dari provider yang aktif.

        Sejak API Hotellook ditutup permanen, tidak ada provider harga hotel.
        Karena itu ``hotels`` selalu kosong dan yang tersedia hanya
        ``hotel_booking_links`` (tautan resmi, tanpa harga) — tidak ada harga
        kamar yang dikarang.
        """
        try:
            offers, statuses = await self._collect(
                kinds={KIND_HOTEL},
                location=location,
                checkin=checkin,
                checkout=checkout,
            )
        except Exception as exc:
            logger.error("Agregasi hotel gagal total: %s", exc, exc_info=True)
            return {
                "hotels": [],
                "hotel_booking_links": [],
                "providers_status": [],
                "successful_scrapers": 0,
                "failed_scrapers": 0,
                "failures": [str(exc)],
                "data_source": "no_live_provider",
                "is_simulated": False,
                "source_verified": False,
                "data_source_note": NO_HOTEL_PROVIDER_NOTE,
            }

        # Hanya penawaran BERHARGA yang masuk ke ``hotels``. Tautan resmi
        # (tanpa harga) dipisahkan ke ``hotel_booking_links`` agar UI tidak
        # pernah menampilkan "hotel" tanpa harga nyata.
        priced = [offer for offer in offers if offer.has_price]
        link_only = [offer for offer in offers if not offer.has_price]

        hotels = [offer.to_dict() for offer in priced]
        hotels.sort(key=lambda item: item.get("price") or 0)
        hotel_booking_links = [offer.to_dict() for offer in link_only]
        verified = bool(hotels)

        return {
            "hotels": hotels,
            "hotel_booking_links": hotel_booking_links,
            "providers_status": statuses,
            "successful_scrapers": sum(1 for s in statuses if s.get("ok")),
            "failed_scrapers": sum(
                1 for s in statuses if s.get("configured") and not s.get("ok")
            ),
            "failures": [s.get("error") for s in statuses if s.get("error")],
            "data_source": "live_external" if verified else "no_live_provider",
            "is_simulated": False,
            "source_verified": verified,
            "data_source_note": LIVE_NOTE if verified else NO_HOTEL_PROVIDER_NOTE,
        }

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    async def _collect(
        self, kinds: Optional[Set[str]] = None, **kwargs
    ) -> tuple[List[Offer], List[Dict[str, Any]]]:
        offers: List[Offer] = []
        statuses: List[Dict[str, Any]] = []
        selected: List[Any] = []

        for provider in self.providers:
            if kinds is not None and provider.kind not in kinds:
                continue
            if not provider.is_configured():
                statuses.append(provider.health().to_dict())
                continue
            selected.append(provider)

        if selected:
            results = await asyncio.gather(
                *[self._run_one(provider, **kwargs) for provider in selected],
                return_exceptions=True,
            )
            for provider, result in zip(selected, results):
                if isinstance(result, BaseException):
                    statuses.append(self._error_status(provider, result))
                    continue
                provider_offers, status = result
                offers.extend(provider_offers)
                statuses.append(status)

            log_event(
                logger,
                "provider_aggregate",
                kinds=sorted(kinds) if kinds else "all",
                called=len(selected),
                ok=sum(1 for status in statuses if status.get("ok")),
                failed=sum(
                    1
                    for status in statuses
                    if status.get("configured") and not status.get("ok")
                ),
                skipped=sum(1 for status in statuses if status.get("skipped")),
                offers=len(offers),
            )

        return offers, statuses

    async def _run_one(
        self, provider: Any, **kwargs
    ) -> tuple[List[Offer], Dict[str, Any]]:
        """Jalankan satu provider: breaker → retry → timeout proporsional."""
        provider_cfg = self.config.providers
        breaker = self.breakers.get(provider.name)
        timeout = provider_cfg.timeout_for_kind(getattr(provider, "kind", ""))
        kind = getattr(provider, "kind", "unknown")

        snapshot = breaker.snapshot()
        if not breaker.allow_request():
            retry_after = snapshot.get("retry_after_seconds")
            wait_note = (
                f"; coba lagi ~{retry_after:.0f}s lagi" if retry_after else ""
            )
            log_event(
                logger,
                "provider_skipped",
                level=logging.WARNING,
                provider=provider.name,
                kind=kind,
                reason="circuit_open",
                retry_after_seconds=retry_after,
            )
            return [], ProviderStatus(
                name=provider.name,
                kind=kind,
                configured=True,
                ok=False,
                error=f"Circuit breaker terbuka{wait_note}",
                breaker_state=snapshot.get("state"),
                skipped=True,
                timeout_seconds=timeout,
            ).to_dict()

        policy = RetryPolicy(
            max_attempts=max(int(getattr(provider_cfg, "retry_attempts", 1)), 0) + 1,
            base_delay_seconds=float(
                getattr(provider_cfg, "retry_backoff_seconds", 0.5)
            ),
            max_delay_seconds=float(
                getattr(provider_cfg, "retry_max_backoff_seconds", 4.0)
            ),
        )
        metrics = self.metrics.get(provider.name)
        attempts_made = 0
        started = time.perf_counter()

        async def _attempt() -> List[Offer]:
            nonlocal attempts_made
            attempts_made += 1
            return await asyncio.wait_for(provider.search(**kwargs), timeout=timeout)

        def _on_retry(attempt: int, delay: float, exc: BaseException) -> None:
            metrics.record_retry()
            log_event(
                logger,
                "provider_retry",
                level=logging.WARNING,
                provider=provider.name,
                kind=kind,
                next_attempt=attempt + 1,
                delay_seconds=round(delay, 2),
                error=f"{type(exc).__name__}: {exc}",
            )

        try:
            offers, _ = await run_with_retry(
                _attempt, policy, on_retry=_on_retry
            )
        except BaseException as exc:  # noqa: BLE001 - dilaporkan sebagai status
            latency_ms = int((time.perf_counter() - started) * 1000)
            timed_out = isinstance(exc, asyncio.TimeoutError)
            if timed_out:
                error_text = f"timeout > {timeout:g}s"
            elif isinstance(exc, ProviderError):
                error_text = str(exc)
            else:
                error_text = f"{type(exc).__name__}: {exc}"

            breaker.record_failure(exc)
            metrics.record_failure(error_text, latency_ms, timeout=timed_out)
            log_event(
                logger,
                "provider_call",
                level=logging.WARNING,
                provider=provider.name,
                kind=kind,
                ok=False,
                latency_ms=latency_ms,
                attempts=attempts_made,
                timeout_seconds=timeout,
                error=error_text,
                breaker_state=breaker.state,
            )
            return [], ProviderStatus(
                name=provider.name,
                kind=kind,
                configured=True,
                ok=False,
                latency_ms=latency_ms,
                error=error_text,
                attempts=attempts_made,
                breaker_state=breaker.state,
                timeout_seconds=timeout,
            ).to_dict()

        latency_ms = int((time.perf_counter() - started) * 1000)
        breaker.record_success()
        metrics.record_success(latency_ms, len(offers))
        log_event(
            logger,
            "provider_call",
            provider=provider.name,
            kind=kind,
            ok=True,
            latency_ms=latency_ms,
            offer_count=len(offers),
            attempts=attempts_made,
            timeout_seconds=timeout,
            breaker_state=breaker.state,
        )
        return offers, ProviderStatus(
            name=provider.name,
            kind=kind,
            configured=True,
            ok=True,
            latency_ms=latency_ms,
            offer_count=len(offers),
            attempts=attempts_made,
            breaker_state=breaker.state,
            timeout_seconds=timeout,
        ).to_dict()

    def providers_status(self) -> List[Dict[str, Any]]:
        """Status kesehatan provider (tanpa jaringan) untuk panel UI.

        Menggabungkan health statis (konfigurasi) dengan state runtime:
        circuit breaker + metrik in-memory sejak proses backend berjalan.
        """
        items: List[Dict[str, Any]] = []
        for provider in self.providers:
            item = provider.health().to_dict()
            breaker = self.breakers.get(provider.name).snapshot()
            item["breaker"] = breaker
            item["metrics"] = self.metrics.get(provider.name).to_dict()
            item["available"] = bool(item.get("configured")) and breaker["state"] != "open"
            items.append(item)
        return items

    def resilience_info(self) -> Dict[str, Any]:
        """Ringkasan kebijakan ketahanan yang sedang aktif (untuk transparansi)."""
        provider_cfg = self.config.providers
        return {
            "retry_attempts": int(getattr(provider_cfg, "retry_attempts", 1)),
            "retry_backoff_seconds": float(
                getattr(provider_cfg, "retry_backoff_seconds", 0.5)
            ),
            "retry_max_backoff_seconds": float(
                getattr(provider_cfg, "retry_max_backoff_seconds", 4.0)
            ),
            "breaker_failure_threshold": int(
                getattr(provider_cfg, "breaker_failure_threshold", 3)
            ),
            "breaker_recovery_seconds": float(
                getattr(provider_cfg, "breaker_recovery_seconds", 60.0)
            ),
            "timeouts_seconds": {
                "flight": provider_cfg.timeout_for_kind("flight"),
                "train": provider_cfg.timeout_for_kind("train"),
                "hotel": provider_cfg.timeout_for_kind("hotel"),
            },
        }

    @staticmethod
    def _error_status(provider: Any, exc: BaseException) -> Dict[str, Any]:
        return ProviderStatus(
            name=getattr(provider, "name", "provider"),
            kind=getattr(provider, "kind", "unknown"),
            configured=True,
            ok=False,
            error=f"{type(exc).__name__}: {exc}",
        ).to_dict()

    def _build_transport_result(
        self, offers: List[Offer], statuses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        priced = [offer for offer in offers if offer.has_price]
        link_only = [offer for offer in offers if not offer.has_price]

        trains = [offer.to_dict() for offer in priced if offer.kind == KIND_TRAIN]
        flights = [offer.to_dict() for offer in priced if offer.kind == KIND_FLIGHT]
        trains.sort(key=lambda item: item.get("price") or 0)
        flights.sort(key=lambda item: item.get("price") or 0)

        all_items = trains + flights
        all_items.sort(key=lambda item: item.get("price") or 0)
        self._mark_cheapest(all_items)

        verified = bool(priced)

        return {
            "trains": trains,
            "flights": flights,
            "all_sorted_by_price": all_items,
            "comparison_summary": self._comparison_summary(trains, flights),
            "total_count": len(all_items),
            "booking_links": [offer.to_dict() for offer in link_only],
            "providers_status": statuses,
            "scrape_success": verified,
            "scrape_error": None if verified else NO_LIVE_PROVIDER_ERROR,
            "external_source_attempted": any(s.get("configured") for s in statuses),
            "external_source_verified": verified,
            "data_source": "live_external" if verified else "no_live_provider",
            "is_simulated": False,
            "source_verified": verified,
            "data_source_note": LIVE_NOTE if verified else NO_LIVE_PROVIDER_NOTE,
        }

    @staticmethod
    def _mark_cheapest(items: List[Dict[str, Any]]) -> None:
        if not items:
            return
        min_price = items[0].get("price") or 0
        for item in items:
            price = item.get("price") or 0
            item["is_cheapest"] = price == min_price
            item["savings_vs_this"] = price - min_price

    @staticmethod
    def _comparison_summary(
        trains: List[Dict[str, Any]], flights: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        combined = sorted(trains + flights, key=lambda item: item.get("price") or 0)
        cheapest_train = trains[0] if trains else None
        cheapest_flight = flights[0] if flights else None

        difference = 0
        if cheapest_train and cheapest_flight:
            difference = (cheapest_flight.get("price") or 0) - (
                cheapest_train.get("price") or 0
            )

        return {
            "cheapest_overall": combined[0] if combined else None,
            "cheapest_train": cheapest_train,
            "cheapest_flight": cheapest_flight,
            "price_difference": difference,
            "has_train": bool(trains),
            "has_flight": bool(flights),
        }
