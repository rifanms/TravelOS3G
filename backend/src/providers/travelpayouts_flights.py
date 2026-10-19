"""Provider penerbangan via Travelpayouts / Aviasales Data API (token gratis).

Catatan kejujuran data
----------------------
Endpoint publik Travelpayouts mengembalikan harga **agregat/cache** dari
pencarian pengguna — BUKAN ketersediaan real-time. Karena itu setiap
penawaran diberi ``confidence="indicative"`` dan ``is_simulated=False``:
datanya nyata berasal dari provider, tetapi tidak boleh diklaim sebagai live.

Bila bentuk respons tidak dikenal, provider mengembalikan daftar kosong dan
status error yang jujur — tidak ada harga/nama penerbangan yang dikarang.

Kredensial: ``TRAVELPAYOUTS_TOKEN`` (registrasi gratis di travelpayouts.com).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ..http_client import AsyncHttpClient, HttpError
from .base import (
    CONFIDENCE_INDICATIVE,
    KIND_FLIGHT,
    Offer,
    ProviderError,
    TicketProvider,
    format_idr,
)
from .fx import FxConverter
from .iata import resolve_iata

logger = logging.getLogger(__name__)

BASE_URL = "https://api.travelpayouts.com"
AVIASALES_LINK_PREFIX = "https://www.aviasales.com"


class TravelpayoutsFlightsProvider(TicketProvider):
    name = "travelpayouts_flights"
    kind = KIND_FLIGHT
    confidence = CONFIDENCE_INDICATIVE

    def __init__(self, config: Any = None, http: Optional[AsyncHttpClient] = None, fx: Optional[FxConverter] = None):
        super().__init__(config)
        self._http = http
        self._fx = fx or FxConverter()

    def is_configured(self) -> bool:
        return bool(self.config and getattr(self.config, "travelpayouts_token", ""))

    @property
    def http(self) -> AsyncHttpClient:
        if self._http is None:
            self._http = AsyncHttpClient(
                user_agent=getattr(self.config, "user_agent", "TravelOS/1.0"),
                timeout_seconds=float(getattr(self.config, "timeout_seconds", 8.0)),
            )
        return self._http

    async def search(self, **kwargs) -> List[Offer]:
        origin = kwargs.get("origin") or ""
        destination = kwargs.get("destination") or ""
        date = kwargs.get("date") or ""
        date_to = kwargs.get("date_to") or date
        transport_type = kwargs.get("transport_type", "all")

        if transport_type not in ("all", "flight", None, ""):
            return []

        if not self.is_configured():
            return []

        origin_code = resolve_iata(origin)
        destination_code = resolve_iata(destination)
        if not origin_code or not destination_code:
            raise ProviderError(
                "Kode IATA tidak ditemukan untuk "
                f"'{origin or '?'}' -> '{destination or '?'}'. "
                "Travelpayouts memerlukan kode IATA bandara."
            )

        currency = (getattr(self.config, "target_currency", "IDR") or "IDR").lower()

        payload, basis = await self._fetch(origin_code, destination_code, date, currency)
        offers = self._parse(
            payload,
            origin_code,
            destination_code,
            basis=basis,
            requested_from=date,
            requested_to=date_to,
        )
        logger.info(
            "Travelpayouts flights %s->%s: %d penawaran indikatif (basis=%s)",
            origin_code,
            destination_code,
            len(offers),
            basis,
        )
        return offers

    async def _fetch(
        self, origin_code: str, destination_code: str, date: str, currency: str
    ) -> tuple[Any, str]:
        """Kembalikan ``(payload, basis)`` dengan ``basis`` = cara harga didapat.

        - ``exact_date``        : endpoint daftar penawaran (per tanggal).
        - ``cheapest_in_month`` : cadangan termurah sebulan (tanggal pasti
          BUKAN tanggal yang diminta pengguna).
        """
        token = self.config.travelpayouts_token
        base_params: Dict[str, Any] = {
            "origin": origin_code,
            "destination": destination_code,
            "currency": currency,
            "token": token,
        }

        # 1) Endpoint "prices for dates" (daftar penawaran terkini).
        params = dict(base_params)
        if date:
            params["departure_at"] = date
        params.update({"limit": 30, "page": 1, "sorting": "price", "one_way": "true"})
        try:
            payload = await self.http.get_json(f"{BASE_URL}/aviasales/v3/prices_for_dates", params)
            if self._has_rows(payload):
                return payload, "exact_date"
        except HttpError as exc:
            logger.warning("prices_for_dates gagal: %s", exc)

        # 2) Cadangan: endpoint "cheap prices" (bulanan, tanpa tanggal pasti).
        fallback_params = dict(base_params)
        if date and len(date) >= 7:
            fallback_params["depart_date"] = date[:7]
        fallback_params.update({"page": 1})
        try:
            payload = await self.http.get_json(f"{BASE_URL}/v1/prices/cheap", fallback_params)
            return payload, "cheapest_in_month"
        except HttpError as exc:
            raise ProviderError(f"Travelpayouts tidak dapat dihubungi: {exc}") from exc

    @staticmethod
    def _has_rows(payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        data = payload.get("data")
        if isinstance(data, list):
            return len(data) > 0
        if isinstance(data, dict):
            return len(data) > 0
        return False

    def _parse(
        self,
        payload: Any,
        origin_code: str,
        destination_code: str,
        basis: str = "exact_date",
        requested_from: str = "",
        requested_to: str = "",
    ) -> List[Offer]:
        if not isinstance(payload, dict):
            raise ProviderError("Respons Travelpayouts tidak dikenali (bukan objek JSON).")

        if payload.get("success") is False:
            error = payload.get("error") or "permintaan ditolak provider"
            raise ProviderError(f"Travelpayouts menolak permintaan: {error}")

        currency = str(payload.get("currency") or getattr(self.config, "target_currency", "IDR")).upper()
        data = payload.get("data")

        kwargs = {
            "currency": currency,
            "origin_code": origin_code,
            "destination_code": destination_code,
            "basis": basis,
            "requested_from": requested_from,
            "requested_to": requested_to,
        }

        if isinstance(data, list):
            return self._parse_prices_for_dates(data, **kwargs)
        if isinstance(data, dict):
            return self._parse_cheap(data, **kwargs)

        raise ProviderError("Struktur respons Travelpayouts tidak dikenal (field 'data' kosong).")

    def _parse_prices_for_dates(
        self,
        rows: List[Dict[str, Any]],
        currency: str,
        origin_code: str,
        destination_code: str,
        basis: str = "exact_date",
        requested_from: str = "",
        requested_to: str = "",
    ) -> List[Offer]:
        offers: List[Offer] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            offer = self._build_offer(
                raw_price=row.get("price"),
                currency=currency,
                airline=row.get("airline"),
                flight_number=row.get("flight_number"),
                departure_at=row.get("departure_at"),
                transfers=row.get("transfers"),
                link=row.get("link"),
                origin_code=row.get("origin") or origin_code,
                destination_code=row.get("destination") or destination_code,
                basis=basis,
                requested_from=requested_from,
                requested_to=requested_to,
            )
            if offer is not None:
                offers.append(offer)
        return offers

    def _parse_cheap(
        self,
        data: Dict[str, Any],
        currency: str,
        origin_code: str,
        destination_code: str,
        basis: str = "cheapest_in_month",
        requested_from: str = "",
        requested_to: str = "",
    ) -> List[Offer]:
        offers: List[Offer] = []
        for destination_key, entries in data.items():
            if isinstance(entries, dict):
                rows = list(entries.values())
            elif isinstance(entries, list):
                rows = entries
            else:
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                offer = self._build_offer(
                    raw_price=row.get("price"),
                    currency=currency,
                    airline=row.get("airline"),
                    flight_number=row.get("flight_number"),
                    departure_at=row.get("departure_at"),
                    transfers=row.get("number_of_changes"),
                    link=row.get("link"),
                    origin_code=origin_code,
                    destination_code=destination_key or destination_code,
                    basis=basis,
                    requested_from=requested_from,
                    requested_to=requested_to,
                )
                if offer is not None:
                    offers.append(offer)
        return offers

    def _build_offer(
        self,
        *,
        raw_price: Any,
        currency: str,
        airline: Any,
        flight_number: Any,
        departure_at: Any,
        transfers: Any,
        link: Any,
        origin_code: str,
        destination_code: str,
        basis: str = "exact_date",
        requested_from: str = "",
        requested_to: str = "",
    ) -> Optional[Offer]:
        try:
            amount = float(raw_price)
        except (TypeError, ValueError):
            return None
        if amount <= 0:
            return None

        idr_price, is_estimate = self._fx.to_idr(amount, currency)
        if idr_price is None:
            return None

        departure_time = None
        departure_date = None
        if isinstance(departure_at, str) and "T" in departure_at:
            departure_date, _, departure_time = departure_at.partition("T")
            departure_time = departure_time[:5]
        elif isinstance(departure_at, str) and departure_at:
            departure_date = departure_at[:10]

        price_basis = self._price_basis(basis, departure_date, requested_from, requested_to)

        note = (
            "Harga indikatif dari data agregat Travelpayouts; bukan "
            "ketersediaan real-time."
            + (" Kurs dikonversi dengan estimasi." if is_estimate else "")
        )
        if price_basis == "cheapest_in_month":
            note += (
                f" Tanggal penawaran ({departure_date or 'tidak diketahui'}) adalah "
                "tarif TERMURAH pada bulan tersebut — BUKAN rentang tanggal yang "
                "Anda cari."
            )
        elif price_basis == "nearby_date":
            note += (
                f" Tanggal penawaran ({departure_date or 'tidak diketahui'}) di luar "
                "rentang tanggal pencarian Anda."
            )

        details: Dict[str, Any] = {
            "source": "Travelpayouts",
            "airline": airline or None,
            "flight_number": flight_number or None,
            "departure_time": departure_time,
            "departure_date": departure_date,
            "arrival_time": None,
            "duration": None,
            "origin_airport": origin_code,
            "dest_airport": destination_code,
            "transfers": transfers,
            "price": round(idr_price),
            "price_formatted": format_idr(idr_price),
            "price_original": amount,
            "price_original_currency": currency,
            "price_is_estimate": bool(is_estimate),
            "price_basis": price_basis,
            "requested_date_from": requested_from or None,
            "requested_date_to": requested_to or None,
            "note": note,
        }

        return Offer(
            provider=self.name,
            kind=KIND_FLIGHT,
            title=f"{airline or 'Penerbangan'} {flight_number or ''}".strip(),
            price=round(idr_price),
            currency="IDR",
            confidence=CONFIDENCE_INDICATIVE,
            deep_link=self._build_link(link),
            details=details,
        )

    @staticmethod
    def _price_basis(
        basis: str, departure_date: Optional[str], requested_from: str, requested_to: str
    ) -> str:
        """Tentukan secara jujur apakah tanggal penawaran sesuai pencarian.

        - ``requested_date``     : tanggal ada di dalam rentang yang diminta.
        - ``nearby_date``        : dari endpoint per-tanggal, tetapi di luar rentang.
        - ``cheapest_in_month``  : hasil cadangan termurah sebulan (tanggal bebas).
        """
        if basis == "cheapest_in_month":
            return "cheapest_in_month"
        if not departure_date or not requested_from:
            return "requested_date"
        start = requested_from[:10]
        end = (requested_to or requested_from)[:10]
        if start <= departure_date <= end:
            return "requested_date"
        return "nearby_date"

    def _build_link(self, link: Any) -> str:
        marker = getattr(self.config, "travelpayouts_marker", "") or ""
        if isinstance(link, str) and link:
            url = link if link.startswith("http") else f"{AVIASALES_LINK_PREFIX}{link}"
        else:
            url = AVIASALES_LINK_PREFIX
        if marker and "marker=" not in url:
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}marker={marker}"
        return url
