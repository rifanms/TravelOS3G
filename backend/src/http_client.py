"""Klien HTTP async tipis (aiohttp) dengan User-Agent & timeout seragam.

Dipakai bersama oleh provider tiket (Fase 1) dan sumber tempat (Fase 2).
Mendukung pembatasan laju (rate limit) minimal — wajib untuk Nominatim yang
membatasi 1 request/detik.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, Mapping, Optional, Tuple

import aiohttp

logger = logging.getLogger(__name__)


class HttpError(RuntimeError):
    """Kegagalan HTTP/parsing yang boleh dilaporkan sebagai status provider."""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


class AsyncHttpClient:
    """Pembungkus tipis ``aiohttp`` dengan timeout dan rate limit opsional."""

    def __init__(
        self,
        user_agent: str,
        timeout_seconds: float = 12.0,
        min_interval_seconds: float = 0.0,
    ):
        self.user_agent = user_agent
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._min_interval = min_interval_seconds
        self._lock = asyncio.Lock()
        self._last_request_at = 0.0

    async def _throttle(self) -> None:
        if self._min_interval <= 0:
            return
        async with self._lock:
            loop = asyncio.get_running_loop()
            now = loop.time()
            wait_for = self._min_interval - (now - self._last_request_at)
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self._last_request_at = loop.time()

    def _headers(self, extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
        if extra:
            headers.update(dict(extra))
        return headers

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        data: Optional[Mapping[str, Any]] = None,
        json_body: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        expect_json: bool = True,
        timeout_seconds: Optional[float] = None,
    ) -> Any:
        await self._throttle()
        timeout = (
            aiohttp.ClientTimeout(total=timeout_seconds)
            if timeout_seconds
            else self._timeout
        )
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(
                    method,
                    url,
                    params=params,
                    data=data,
                    json=json_body,
                    headers=self._headers(headers),
                ) as response:
                    text = await response.text()
                    if response.status >= 400:
                        raise HttpError(
                            f"HTTP {response.status} dari {url}",
                            status=response.status,
                        )
                    if not expect_json:
                        return text
                    try:
                        return json.loads(text)
                    except ValueError as exc:
                        raise HttpError(f"Respons bukan JSON dari {url}: {exc}")
        except aiohttp.ClientError as exc:
            raise HttpError(f"Gagal menghubungi {url}: {exc}") from exc
        except asyncio.TimeoutError as exc:
            raise HttpError(f"Timeout saat menghubungi {url}") from exc

    async def get_json(
        self,
        url: str,
        params: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Any:
        return await self._request(
            "GET", url, params=params, headers=headers, timeout_seconds=timeout_seconds
        )

    async def get_bytes(
        self,
        url: str,
        params: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Tuple[bytes, str]:
        """Ambil konten biner (mis. gambar). Kembalikan ``(bytes, content_type)``.

        Dipakai proxy foto tempat agar API key Google tetap di sisi server.
        """
        await self._throttle()
        timeout = (
            aiohttp.ClientTimeout(total=timeout_seconds)
            if timeout_seconds
            else self._timeout
        )
        merged = {"Accept": "image/*"}
        if headers:
            merged.update(dict(headers))
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    url, params=params, headers=self._headers(merged)
                ) as response:
                    if response.status >= 400:
                        raise HttpError(
                            f"HTTP {response.status} dari {url}",
                            status=response.status,
                        )
                    return await response.read(), response.headers.get("Content-Type", "")
        except aiohttp.ClientError as exc:
            raise HttpError(f"Gagal menghubungi {url}: {exc}") from exc
        except asyncio.TimeoutError as exc:
            raise HttpError(f"Timeout saat menghubungi {url}") from exc

    async def post_form_json(
        self,
        url: str,
        data: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Any:
        return await self._request(
            "POST", url, data=data, headers=headers, timeout_seconds=timeout_seconds
        )

    async def post_json(
        self,
        url: str,
        json_body: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Any:
        merged = dict(headers or {})
        merged.setdefault("Content-Type", "application/json")
        return await self._request(
            "POST",
            url,
            json_body=json_body,
            headers=merged,
            timeout_seconds=timeout_seconds,
        )
