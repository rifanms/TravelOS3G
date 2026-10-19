"""Konversi mata uang untuk harga provider.

Harga dari provider (mis. Travelpayouts) sering dalam USD/EUR/RUB. Modul ini
mengonversinya ke IDR dengan kurs yang di-cache 24 jam. Bila API kurs tidak
terjangkau, tabel kurs cadangan dipakai dan hasilnya WAJIB ditandai sebagai
estimasi (``is_estimate=True``) oleh pemanggil.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

FX_API_URL = "https://open.er-api.com/v6/latest/USD"

# Kurs cadangan (perkiraan kasar, hanya dipakai bila API kurs gagal).
FALLBACK_RATES_TO_IDR: Dict[str, float] = {
    "IDR": 1.0,
    "USD": 16000.0,
    "EUR": 17300.0,
    "RUB": 175.0,
    "SGD": 11900.0,
    "MYR": 3600.0,
    "AUD": 10500.0,
    "JPY": 105.0,
    "GBP": 20200.0,
    "CNY": 2250.0,
    "THB": 460.0,
    "HKD": 2050.0,
    "KRW": 11.6,
    "INR": 190.0,
    "PHP": 280.0,
    "VND": 0.65,
    "TWD": 500.0,
}


class FxConverter:
    """Konverter mata uang dengan cache in-memory."""

    def __init__(self, ttl_seconds: int = 86400):
        self._rates: Optional[Dict[str, float]] = None
        self._fetched_at: float = 0.0
        self._ttl = ttl_seconds

    def _load_live_rates(self) -> Optional[Dict[str, float]]:
        try:
            import requests  # type: ignore
        except ImportError:
            return None

        try:
            response = requests.get(FX_API_URL, timeout=5)
            response.raise_for_status()
            payload = response.json()
            if payload.get("result") != "success":
                return None
            usd_rates = payload.get("rates") or {}
            usd_to_idr = float(usd_rates.get("IDR"))
            if usd_to_idr <= 0:
                return None

            rates: Dict[str, float] = {"IDR": 1.0}
            for code, value in usd_rates.items():
                try:
                    rate = float(value)
                except (TypeError, ValueError):
                    continue
                if rate <= 0:
                    continue
                rates[code.upper()] = usd_to_idr / rate
            return rates
        except Exception as exc:  # jaringan/parsing apa pun -> pakai cadangan
            logger.warning("Gagal mengambil kurs live, memakai kurs cadangan: %s", exc)
            return None

    def _rates_table(self) -> Tuple[Dict[str, float], bool]:
        """Kembalikan ``(tabel_kurs_ke_idr, is_estimate)``."""
        now = time.time()
        if self._rates is not None and (now - self._fetched_at) < self._ttl:
            return self._rates, False

        live = self._load_live_rates()
        if live:
            self._rates = live
            self._fetched_at = now
            return live, False

        return FALLBACK_RATES_TO_IDR, True

    def to_idr(self, amount: Optional[float], currency: Optional[str]) -> Tuple[Optional[float], bool]:
        """Konversi ``amount`` dari ``currency`` ke IDR.

        Returns:
            ``(nilai_idr, is_estimate)``. ``nilai_idr`` None bila mata uang
            tidak dikenal (pemanggil harus mengabaikan harga tersebut).
        """
        if amount is None:
            return None, False

        code = (currency or "IDR").strip().upper() or "IDR"
        if code == "IDR":
            return float(amount), False

        table, is_estimate = self._rates_table()
        rate = table.get(code)
        if rate is None:
            return None, True
        return float(amount) * rate, is_estimate
