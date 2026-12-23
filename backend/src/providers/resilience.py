"""Ketahanan provider: circuit breaker + kebijakan retry (Fase 4).

Tujuan: kegagalan satu provider **tidak** memperlambat seluruh pencarian dan
tidak diulang tanpa batas. Semua perilaku bisa dikonfigurasi lewat env
(``PROVIDER_BREAKER_*`` / ``PROVIDER_RETRY_*``) — lihat ``src/config.py``.

Catatan kejujuran: circuit breaker hanya menghemat waktu & kuota. Ia **tidak**
membuat data palsu muncul; provider yang terbuka tetap dilaporkan
``ok=false`` beserta alasannya.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from ..http_client import HttpError

STATE_CLOSED = "closed"
STATE_OPEN = "open"
STATE_HALF_OPEN = "half_open"

# Status HTTP yang layak dicoba ulang (transien). 4xx lain (401/403/404)
# menunjukkan masalah konfigurasi/permintaan → percuma diulang.
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})


class CircuitOpenError(RuntimeError):
    """Provider dilewati karena circuit breaker sedang terbuka."""

    def __init__(self, name: str, retry_after_seconds: Optional[float] = None):
        suffix = (
            f" (coba lagi ~{retry_after_seconds:.0f}s lagi)"
            if retry_after_seconds and retry_after_seconds > 0
            else ""
        )
        super().__init__(f"Circuit breaker '{name}' terbuka{suffix}")


def _iso_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class CircuitBreaker:
    """Circuit breaker tiga keadaan: closed → open → half_open.

    - ``closed``    : panggilan diizinkan.
    - ``open``      : panggilan dilewati sampai ``recovery_seconds`` berlalu.
    - ``half_open`` : hanya ``half_open_max_calls`` panggilan uji diizinkan;
      sukses menutup breaker, gagal membukanya kembali.
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 3,
        recovery_seconds: float = 60.0,
        half_open_max_calls: int = 1,
        clock: Optional[Callable[[], float]] = None,
    ):
        self.name = name
        self.failure_threshold = max(int(failure_threshold), 1)
        self.recovery_seconds = max(float(recovery_seconds), 0.0)
        self.half_open_max_calls = max(int(half_open_max_calls), 1)
        self._clock = clock or time.monotonic

        self._state = STATE_CLOSED
        self._opened_at: Optional[float] = None
        self._half_open_calls = 0
        self._consecutive_failures = 0
        self._total_failures = 0
        self._total_successes = 0
        self._last_error: Optional[str] = None
        self._last_failure_at: Optional[str] = None
        self._last_success_at: Optional[str] = None

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @property
    def state(self) -> str:
        if self._state == STATE_OPEN and self._opened_at is not None:
            if self._clock() - self._opened_at >= self.recovery_seconds:
                self._state = STATE_HALF_OPEN
                self._half_open_calls = 0
        return self._state

    @property
    def retry_after_seconds(self) -> Optional[float]:
        if self._state != STATE_OPEN or self._opened_at is None:
            return None
        remaining = self.recovery_seconds - (self._clock() - self._opened_at)
        return round(max(remaining, 0.0), 1)

    def allow_request(self) -> bool:
        state = self.state
        if state == STATE_CLOSED:
            return True
        if state == STATE_OPEN:
            return False
        if self._half_open_calls >= self.half_open_max_calls:
            return False
        self._half_open_calls += 1
        return True

    # ------------------------------------------------------------------
    # Pencatatan hasil
    # ------------------------------------------------------------------

    def record_success(self) -> None:
        self._state = STATE_CLOSED
        self._opened_at = None
        self._half_open_calls = 0
        self._consecutive_failures = 0
        self._total_successes += 1
        self._last_success_at = _iso_now()

    def record_failure(self, error: Any = None) -> None:
        self._total_failures += 1
        self._last_error = str(error) if error is not None else "unknown error"
        self._last_failure_at = _iso_now()

        if self._state == STATE_HALF_OPEN:
            # Uji half-open gagal → langsung buka lagi.
            self._open()
            return

        self._consecutive_failures += 1
        if self._consecutive_failures >= self.failure_threshold:
            self._open()

    def _open(self) -> None:
        self._state = STATE_OPEN
        self._opened_at = self._clock()
        self._half_open_calls = 0

    def reset(self) -> None:
        self._state = STATE_CLOSED
        self._opened_at = None
        self._half_open_calls = 0
        self._consecutive_failures = 0
        self._last_error = None

    def snapshot(self) -> Dict[str, Any]:
        state = self.state
        return {
            "name": self.name,
            "state": state,
            "failure_threshold": self.failure_threshold,
            "recovery_seconds": self.recovery_seconds,
            "consecutive_failures": self._consecutive_failures,
            "total_failures": self._total_failures,
            "total_successes": self._total_successes,
            "last_error": self._last_error,
            "last_failure_at": self._last_failure_at,
            "last_success_at": self._last_success_at,
            "retry_after_seconds": self.retry_after_seconds if state == STATE_OPEN else None,
        }


class CircuitBreakerRegistry:
    """Membuat & menyimpan breaker per nama provider."""

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_seconds: float = 60.0,
        half_open_max_calls: int = 1,
        clock: Optional[Callable[[], float]] = None,
    ):
        self.failure_threshold = max(int(failure_threshold), 1)
        self.recovery_seconds = max(float(recovery_seconds), 0.0)
        self.half_open_max_calls = max(int(half_open_max_calls), 1)
        self._clock = clock
        self._items: Dict[str, CircuitBreaker] = {}

    def get(self, name: str) -> CircuitBreaker:
        breaker = self._items.get(name)
        if breaker is None:
            breaker = CircuitBreaker(
                name=name,
                failure_threshold=self.failure_threshold,
                recovery_seconds=self.recovery_seconds,
                half_open_max_calls=self.half_open_max_calls,
                clock=self._clock,
            )
            self._items[name] = breaker
        return breaker

    def reset(self) -> None:
        for breaker in self._items.values():
            breaker.reset()

    def snapshot(self) -> List[Dict[str, Any]]:
        return [breaker.snapshot() for breaker in self._items.values()]


@dataclass(frozen=True)
class RetryPolicy:
    """Kebijakan retry dengan exponential backoff (tanpa jitter)."""

    max_attempts: int = 2
    base_delay_seconds: float = 0.5
    max_delay_seconds: float = 4.0

    def delay_for(self, attempt: int) -> float:
        """Jeda sebelum percobaan ke-``attempt+1`` (attempt mulai dari 1)."""
        exponent = max(attempt - 1, 0)
        delay = self.base_delay_seconds * (2 ** exponent)
        return max(min(delay, self.max_delay_seconds), 0.0)


def is_retryable(exc: BaseException) -> bool:
    """True hanya untuk kegagalan transien (timeout/jaringan/5xx/429)."""
    if isinstance(exc, asyncio.TimeoutError):
        return True
    if isinstance(exc, HttpError):
        return exc.status is None or exc.status in RETRYABLE_STATUS
    return False


async def run_with_retry(
    operation: Callable[[], Any],
    policy: RetryPolicy,
    *,
    on_retry: Optional[Callable[[int, float, BaseException], None]] = None,
) -> tuple[Any, int]:
    """Jalankan ``operation`` dengan retry. Kembalikan ``(hasil, jumlah_attempt)``.

    ``operation`` adalah callable tanpa argumen (biasanya ``lambda`` yang
    memanggil provider). Exception terakhir dilempar ulang bila semua
    percobaan habis atau error tidak layak diulang.
    """
    attempts = 0
    while True:
        attempts += 1
        try:
            return await operation(), attempts
        except BaseException as exc:  # noqa: BLE001 - diteruskan ke pemanggil
            if attempts >= max(policy.max_attempts, 1) or not is_retryable(exc):
                raise
            delay = policy.delay_for(attempts)
            if on_retry is not None:
                on_retry(attempts, delay, exc)
            if delay > 0:
                await asyncio.sleep(delay)
