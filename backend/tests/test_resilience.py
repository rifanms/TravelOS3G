"""Pengujian ketahanan & observability provider (Fase 4).

Fokus:
- circuit breaker membuka/menutup pada waktu yang tepat;
- retry HANYA untuk kegagalan transien (timeout/jaringan/5xx/429);
- timeout proporsional per jenis provider;
- metrik & log terstruktur mencatat percobaan yang sebenarnya.
"""

import asyncio
import json
import logging
from typing import Any, List, Optional

import pytest

from src.config import AppConfig, ProviderConfig
from src.http_client import HttpError
from src.observability import MetricsRegistry, ProviderMetrics, log_event
from src.providers.base import KIND_FLIGHT, KIND_TRAIN, Offer, ProviderError, TicketProvider
from src.providers.resilience import (
    STATE_CLOSED,
    STATE_HALF_OPEN,
    STATE_OPEN,
    CircuitBreaker,
    CircuitBreakerRegistry,
    RetryPolicy,
    is_retryable,
    run_with_retry,
)
from src.scraper.orchestrator import ScraperOrchestrator


# --------------------------------------------------------------------------
# Stub provider
# --------------------------------------------------------------------------


class ScriptedProvider(TicketProvider):
    """Provider yang bisa diatur: kind, delay, dan urutan error/hasil."""

    def __init__(
        self,
        name: str = "scripted",
        kind: str = KIND_FLIGHT,
        errors: Optional[List[Optional[BaseException]]] = None,
        delay_seconds: float = 0.0,
        offers: Optional[List[Offer]] = None,
    ):
        super().__init__(None)
        self.name = name
        self.kind = kind
        self._errors = list(errors or [])
        self._delay = delay_seconds
        self._offers = offers or []
        self.calls = 0

    async def search(self, **kwargs) -> List[Offer]:
        self.calls += 1
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._errors:
            error = self._errors.pop(0)
            if error is not None:
                raise error
        return list(self._offers)


def _offer() -> Offer:
    return Offer(
        provider="scripted",
        kind=KIND_FLIGHT,
        title="JT 1",
        price=500000,
        details={"source": "scripted", "price": 500000},
    )


def _config(**overrides: Any) -> AppConfig:
    values = {
        "retry_attempts": 1,
        "retry_backoff_seconds": 0.0,
        "retry_max_backoff_seconds": 0.0,
        "breaker_failure_threshold": 2,
        "breaker_recovery_seconds": 30.0,
        "timeout_flight_seconds": 2.0,
        "timeout_train_seconds": 1.0,
        "timeout_hotel_seconds": 1.0,
    }
    values.update(overrides)
    return AppConfig(providers=ProviderConfig(**values))


# --------------------------------------------------------------------------
# Circuit breaker
# --------------------------------------------------------------------------


class TestCircuitBreaker:
    def test_opens_after_threshold_and_blocks_requests(self):
        breaker = CircuitBreaker("p", failure_threshold=2, recovery_seconds=10)
        assert breaker.allow_request() is True
        breaker.record_failure(ProviderError("gagal 1"))
        assert breaker.state == STATE_CLOSED
        breaker.record_failure(ProviderError("gagal 2"))

        assert breaker.state == STATE_OPEN
        assert breaker.allow_request() is False
        snapshot = breaker.snapshot()
        assert snapshot["state"] == STATE_OPEN
        assert snapshot["consecutive_failures"] == 2
        assert snapshot["last_error"] == "gagal 2"
        assert snapshot["retry_after_seconds"] is not None

    def test_half_open_allows_one_trial_then_closes_on_success(self):
        now = [0.0]
        breaker = CircuitBreaker(
            "p",
            failure_threshold=1,
            recovery_seconds=5,
            clock=lambda: now[0],
        )
        breaker.record_failure(ProviderError("putus"))
        assert breaker.allow_request() is False

        now[0] = 5.0  # masa pemulihan lewat
        assert breaker.state == STATE_HALF_OPEN
        assert breaker.allow_request() is True
        assert breaker.allow_request() is False  # kuota uji habis

        breaker.record_success()
        assert breaker.state == STATE_CLOSED
        assert breaker.allow_request() is True

    def test_half_open_failure_reopens_immediately(self):
        now = [0.0]
        breaker = CircuitBreaker(
            "p", failure_threshold=3, recovery_seconds=5, clock=lambda: now[0]
        )
        for _ in range(3):
            breaker.record_failure("error")
        assert breaker.state == STATE_OPEN

        now[0] = 6.0
        assert breaker.allow_request() is True
        breaker.record_failure("masih error")
        assert breaker.state == STATE_OPEN
        assert breaker.allow_request() is False

    def test_registry_shares_breaker_per_name(self):
        registry = CircuitBreakerRegistry(failure_threshold=1, recovery_seconds=5)
        first = registry.get("a")
        second = registry.get("a")
        assert first is second
        first.record_failure("x")
        assert registry.get("a").state == STATE_OPEN


# --------------------------------------------------------------------------
# Retry policy
# --------------------------------------------------------------------------


class TestRetryPolicy:
    def test_backoff_is_exponential_and_capped(self):
        policy = RetryPolicy(
            max_attempts=4, base_delay_seconds=0.5, max_delay_seconds=1.5
        )
        assert policy.delay_for(1) == 0.5
        assert policy.delay_for(2) == 1.0
        assert policy.delay_for(3) == 1.5  # dibatasi max_delay
        assert policy.delay_for(10) == 1.5

    def test_only_transient_errors_are_retryable(self):
        assert is_retryable(asyncio.TimeoutError())
        assert is_retryable(HttpError("server sibuk", status=503))
        assert is_retryable(HttpError("too many requests", status=429))
        assert is_retryable(HttpError("jaringan putus", status=None))
        assert not is_retryable(HttpError("unauthorized", status=401))
        assert not is_retryable(ProviderError("token salah"))
        assert not is_retryable(ValueError("bug pemrograman"))

    def test_run_with_retry_stops_after_success(self):
        calls = {"n": 0}

        async def flaky():
            calls["n"] += 1
            if calls["n"] < 3:
                raise HttpError("sibuk", status=503)
            return "ok"

        async def scenario():
            return await run_with_retry(
                flaky, RetryPolicy(max_attempts=3, base_delay_seconds=0.0)
            )

        result, attempts = asyncio.run(scenario())
        assert result == "ok"
        assert attempts == 3
        assert calls["n"] == 3

    def test_run_with_retry_does_not_retry_config_errors(self):
        calls = {"n": 0}

        async def broken():
            calls["n"] += 1
            raise ProviderError("token salah")

        async def scenario():
            return await run_with_retry(
                broken, RetryPolicy(max_attempts=3, base_delay_seconds=0.0)
            )

        with pytest.raises(ProviderError):
            asyncio.run(scenario())
        assert calls["n"] == 1


# --------------------------------------------------------------------------
# Orkestrator
# --------------------------------------------------------------------------


class TestOrchestratorResilience:
    def test_transient_failure_is_retried_then_succeeds(self):
        provider = ScriptedProvider(
            errors=[HttpError("sibuk", status=503), None], offers=[_offer()]
        )
        orchestrator = ScraperOrchestrator(
            providers=[provider], config=_config(retry_attempts=1)
        )

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Yogyakarta", "2026-11-01")
        )

        status = result["providers_status"][0]
        assert status["ok"] is True
        assert status["attempts"] == 2
        assert provider.calls == 2
        metrics = orchestrator.metrics.get(provider.name).to_dict()
        assert metrics["successes"] == 1
        assert metrics["retries"] == 1
        assert result["external_source_verified"] is True

    def test_config_error_is_not_retried(self):
        provider = ScriptedProvider(errors=[ProviderError("token invalid")])
        orchestrator = ScraperOrchestrator(
            providers=[provider], config=_config(retry_attempts=3)
        )

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Yogyakarta", "2026-11-01")
        )

        status = result["providers_status"][0]
        assert status["ok"] is False
        assert status["attempts"] == 1
        assert provider.calls == 1
        assert "token invalid" in status["error"]

    def test_breaker_opens_and_prevents_further_calls(self):
        provider = ScriptedProvider(errors=[ProviderError("gagal")] * 10)
        orchestrator = ScraperOrchestrator(
            providers=[provider],
            config=_config(retry_attempts=0, breaker_failure_threshold=2),
        )

        async def run_twice_then_again():
            await orchestrator.scrape_transportation("A", "B", "2026-11-01")
            await orchestrator.scrape_transportation("A", "B", "2026-11-01")
            return await orchestrator.scrape_transportation("A", "B", "2026-11-01")

        result = asyncio.run(run_twice_then_again())

        status = result["providers_status"][0]
        assert status["skipped"] is True
        assert status["breaker_state"] == STATE_OPEN
        assert "Circuit breaker" in status["error"]
        assert provider.calls == 2  # percobaan ketiga tidak memanggil provider

        health = orchestrator.providers_status()[0]
        assert health["available"] is False
        assert health["breaker"]["state"] == STATE_OPEN
        assert health["metrics"]["calls"] == 2

    def test_timeout_is_proportional_to_provider_kind(self):
        train = ScriptedProvider(
            name="slow_train", kind=KIND_TRAIN, delay_seconds=0.2
        )
        orchestrator = ScraperOrchestrator(
            providers=[train],
            config=_config(
                retry_attempts=0,
                timeout_train_seconds=0.05,
            ),
        )

        result = asyncio.run(
            orchestrator.scrape_transportation("Jakarta", "Bandung", "2026-11-01")
        )

        status = result["providers_status"][0]
        assert status["ok"] is False
        assert status["timeout_seconds"] == 0.05
        assert "timeout > 0.05s" in status["error"]
        assert orchestrator.metrics.get("slow_train").to_dict()["timeouts"] == 1

    def test_providers_status_includes_resilience_config(self):
        orchestrator = ScraperOrchestrator(
            providers=[ScriptedProvider(name="stub")], config=_config()
        )
        info = orchestrator.resilience_info()
        assert info["retry_attempts"] == 1
        assert info["breaker_failure_threshold"] == 2
        assert info["timeouts_seconds"]["flight"] == 2.0

        health = orchestrator.providers_status()[0]
        assert health["breaker"]["state"] == STATE_CLOSED
        assert health["available"] is True
        assert "metrics" in health


# --------------------------------------------------------------------------
# Observability
# --------------------------------------------------------------------------


class TestObservability:
    def test_metrics_track_success_failure_and_latency(self):
        metrics = ProviderMetrics("p")
        metrics.record_success(120, 3)
        metrics.record_success(80, 2)
        metrics.record_failure("timeout", 500, timeout=True)
        metrics.record_retry()

        data = metrics.to_dict()
        assert data["calls"] == 3
        assert data["successes"] == 2
        assert data["failures"] == 1
        assert data["timeouts"] == 1
        assert data["retries"] == 1
        assert data["consecutive_failures"] == 1
        assert data["average_latency_ms"] == round((120 + 80 + 500) / 3)
        assert data["success_rate"] == round(2 / 3, 3)
        assert data["last_error"] == "timeout"

    def test_registry_is_isolated_and_resettable(self):
        registry = MetricsRegistry()
        registry.get("a").record_success(10, 1)
        assert registry.snapshot()[0]["name"] == "a"
        assert registry.get("b").to_dict()["calls"] == 0
        registry.reset()
        assert registry.snapshot() == []

    def test_log_event_writes_json_fields(self, caplog):
        logger = logging.getLogger("travelos.test.observability")
        with caplog.at_level(logging.INFO, logger=logger.name):
            log_event(
                logger,
                "provider_call",
                provider="demo",
                ok=False,
                latency_ms=42,
                error="HTTP 503",
            )

        record = caplog.records[-1]
        payload = json.loads(record.getMessage())
        assert payload["event"] == "provider_call"
        assert payload["provider"] == "demo"
        assert payload["ok"] is False
        assert payload["latency_ms"] == 42
        assert payload["error"] == "HTTP 503"
        assert "ts" in payload
