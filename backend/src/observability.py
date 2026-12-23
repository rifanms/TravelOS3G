"""Observability ringan untuk provider (Fase 4).

Dua hal yang disediakan modul ini:

1. ``log_event`` — log terstruktur satu baris (JSON) sehingga latency, error
   asli, dan status provider bisa dicari/diparse. Tidak ada ``except:`` kosong.
2. ``MetricsRegistry`` — metrik in-memory per provider (jumlah panggilan,
   sukses/gagal, retry, latency, error terakhir). Metrik ini **bukan** data
   bisnis: hanya untuk panel kesehatan sumber data di UI.

Tidak ada dependensi eksternal. Semua nilai waktu memakai UTC ISO-8601.
"""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def log_event(
    logger: logging.Logger,
    event: str,
    *,
    level: int = logging.INFO,
    **fields: Any,
) -> None:
    """Tulis satu event terstruktur (JSON) tanpa memecah pembacaan log biasa.

    Contoh keluaran::

        {"event": "provider_call", "ts": "2026-10-22T...", "provider": "...",
         "ok": true, "latency_ms": 812, "offer_count": 4, "attempts": 1}

    ``default=str`` menjamin objek non-JSON (mis. exception) tetap tercatat.
    """
    payload: Dict[str, Any] = {"event": event, "ts": utc_now_iso()}
    payload.update(fields)
    try:
        message = json.dumps(payload, ensure_ascii=False, default=str)
    except (TypeError, ValueError):  # pragma: no cover - defensif
        message = json.dumps({"event": event, "log_error": "unserializable_fields"})
    logger.log(level, message)


@dataclass
class ProviderMetrics:
    """Statistik runtime satu provider (in-memory, sejak proses start)."""

    name: str
    calls: int = 0
    successes: int = 0
    failures: int = 0
    retries: int = 0
    timeouts: int = 0
    consecutive_failures: int = 0
    total_latency_ms: int = 0
    last_latency_ms: Optional[int] = None
    last_offer_count: int = 0
    last_success_at: Optional[str] = None
    last_failure_at: Optional[str] = None
    last_error: Optional[str] = None
    last_error_at: Optional[str] = None

    def record_success(self, latency_ms: int, offer_count: int) -> None:
        self.calls += 1
        self.successes += 1
        self.consecutive_failures = 0
        self.total_latency_ms += max(latency_ms, 0)
        self.last_latency_ms = latency_ms
        self.last_offer_count = offer_count
        self.last_success_at = utc_now_iso()

    def record_failure(
        self,
        error: str,
        latency_ms: Optional[int] = None,
        *,
        timeout: bool = False,
    ) -> None:
        self.calls += 1
        self.failures += 1
        self.consecutive_failures += 1
        if timeout:
            self.timeouts += 1
        if latency_ms is not None:
            self.last_latency_ms = latency_ms
            self.total_latency_ms += max(latency_ms, 0)
        self.last_failure_at = utc_now_iso()
        self.last_error = error
        self.last_error_at = self.last_failure_at

    def record_retry(self) -> None:
        self.retries += 1

    @property
    def average_latency_ms(self) -> Optional[int]:
        if self.calls == 0:
            return None
        return round(self.total_latency_ms / self.calls)

    @property
    def success_rate(self) -> Optional[float]:
        if self.calls == 0:
            return None
        return round(self.successes / self.calls, 3)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "calls": self.calls,
            "successes": self.successes,
            "failures": self.failures,
            "retries": self.retries,
            "timeouts": self.timeouts,
            "consecutive_failures": self.consecutive_failures,
            "average_latency_ms": self.average_latency_ms,
            "last_latency_ms": self.last_latency_ms,
            "last_offer_count": self.last_offer_count,
            "success_rate": self.success_rate,
            "last_success_at": self.last_success_at,
            "last_failure_at": self.last_failure_at,
            "last_error": self.last_error,
            "last_error_at": self.last_error_at,
        }


class MetricsRegistry:
    """Kumpulan :class:`ProviderMetrics` yang aman dipakai dari thread berbeda."""

    def __init__(self) -> None:
        self._items: Dict[str, ProviderMetrics] = {}
        self._lock = threading.Lock()

    def get(self, name: str) -> ProviderMetrics:
        with self._lock:
            metrics = self._items.get(name)
            if metrics is None:
                metrics = ProviderMetrics(name=name)
                self._items[name] = metrics
            return metrics

    def reset(self) -> None:
        with self._lock:
            self._items.clear()

    def snapshot(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [
                {"name": name, **metrics.to_dict()}
                for name, metrics in sorted(self._items.items())
            ]
