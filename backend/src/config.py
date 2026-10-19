"""Konfigurasi terpusat Travel OS (dibaca dari environment / ``backend/.env``).

Fase 1 (provider tiket) dan Fase 2 (sumber tempat wisata & kuliner) memakai
kredensial opsional. Bila kredensial tidak diisi, provider terkait dianggap
TIDAK aktif dan aplikasi menampilkan pesan jujur — bukan data karangan.

Tidak ada rahasia yang di-hardcode di berkas ini.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Akar folder ``backend`` (tempat ``.env`` berada).
BACKEND_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_USER_AGENT = (
    "TravelOS/1.0 (Indonesia travel aggregator; "
    "+https://github.com/travel-os) "
)

_ENV_LOADED = False


def load_env_file(path: Optional[Path] = None) -> None:
    """Muat ``backend/.env`` bila ada (tidak menimpa env yang sudah disetel).

    Memakai ``python-dotenv`` bila tersedia; jika tidak, parser ``KEY=VALUE``
    minimal dipakai sebagai cadangan sehingga aplikasi tetap bisa dikonfigurasi.
    """
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    _ENV_LOADED = True

    env_path = path or (BACKEND_ROOT / ".env")
    if not env_path.exists():
        return

    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _get_str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip()


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _get_int(name: str, default: int) -> int:
    try:
        return int(float(os.getenv(name, "") or default))
    except (TypeError, ValueError):
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "") or default)
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class ProviderConfig:
    """Pengaturan provider tiket (Fase 1)."""

    travelpayouts_token: str = ""
    travelpayouts_marker: str = ""
    target_currency: str = "IDR"
    timeout_seconds: float = 8.0
    enable_scraping: bool = False
    user_agent: str = DEFAULT_USER_AGENT

    @property
    def travelpayouts_enabled(self) -> bool:
        return bool(self.travelpayouts_token)


@dataclass(frozen=True)
class PlacesConfig:
    """Pengaturan sumber tempat wisata & kuliner (Fase 2)."""

    google_places_api_key: str = ""
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    overpass_mirrors: tuple = (
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
    )
    overpass_timeout_seconds: float = 45.0
    overpass_attempts: int = 2
    overpass_retry_backoff_seconds: float = 2.0
    radius_meters: int = 15000
    max_places_per_category: int = 40
    geocode_ttl_days: int = 180
    places_ttl_days: int = 30
    google_ttl_days: int = 7
    max_google_calls_per_search: int = 5
    timeout_seconds: float = 12.0
    user_agent: str = DEFAULT_USER_AGENT

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_places_api_key)


@dataclass(frozen=True)
class OllamaConfig:
    """Pengaturan narator itinerary AI (Fase 3).

    Ollama HANYA menarasikan daftar tempat nyata (OpenStreetMap) — bukan
    sumber fakta. ``enabled=False`` memaksa jalur template deterministik.
    """

    enabled: bool = True
    model: str = "qwen2.5:7b"
    base_url: str = "http://127.0.0.1:11434"
    timeout_seconds: float = 120.0
    max_days: int = 5
    max_places_in_prompt: int = 25


@dataclass(frozen=True)
class AppConfig:
    providers: ProviderConfig = field(default_factory=ProviderConfig)
    places: PlacesConfig = field(default_factory=PlacesConfig)
    ollama: OllamaConfig = field(default_factory=OllamaConfig)

    @classmethod
    def from_env(cls) -> "AppConfig":
        load_env_file()

        providers = ProviderConfig(
            travelpayouts_token=_get_str("TRAVELPAYOUTS_TOKEN"),
            travelpayouts_marker=_get_str("TRAVELPAYOUTS_MARKER"),
            target_currency=_get_str("TARGET_CURRENCY", "IDR").upper() or "IDR",
            timeout_seconds=_get_float("PROVIDER_TIMEOUT_SECONDS", 8.0),
            enable_scraping=_get_bool("ENABLE_SCRAPING", False),
            user_agent=_get_str("HTTP_USER_AGENT", DEFAULT_USER_AGENT) or DEFAULT_USER_AGENT,
        )

        places = PlacesConfig(
            google_places_api_key=_get_str("GOOGLE_PLACES_API_KEY"),
            nominatim_url=_get_str(
                "NOMINATIM_URL", "https://nominatim.openstreetmap.org"
            ).rstrip("/"),
            overpass_url=_get_str(
                "OVERPASS_URL", "https://overpass-api.de/api/interpreter"
            ),
            overpass_mirrors=tuple(
                url.strip()
                for url in _get_str(
                    "OVERPASS_MIRRORS",
                    "https://overpass.kumi.systems/api/interpreter,"
                    "https://overpass.private.coffee/api/interpreter",
                ).split(",")
                if url.strip()
            ),
            overpass_timeout_seconds=_get_float("OVERPASS_TIMEOUT_SECONDS", 45.0),
            overpass_attempts=_get_int("OVERPASS_ATTEMPTS", 2),
            overpass_retry_backoff_seconds=_get_float("OVERPASS_RETRY_BACKOFF_SECONDS", 2.0),
            radius_meters=_get_int("PLACES_RADIUS_METERS", 15000),
            max_places_per_category=_get_int("MAX_PLACES_PER_CATEGORY", 40),
            geocode_ttl_days=_get_int("GEOCODE_TTL_DAYS", 180),
            places_ttl_days=_get_int("PLACES_TTL_DAYS", 30),
            google_ttl_days=_get_int("GOOGLE_TTL_DAYS", 7),
            max_google_calls_per_search=_get_int("MAX_GOOGLE_CALLS_PER_SEARCH", 5),
            timeout_seconds=_get_float("PLACES_TIMEOUT_SECONDS", 12.0),
            user_agent=_get_str("HTTP_USER_AGENT", DEFAULT_USER_AGENT) or DEFAULT_USER_AGENT,
        )

        ollama = OllamaConfig(
            enabled=_get_bool("ENABLE_OLLAMA", True),
            model=_get_str("OLLAMA_MODEL", "qwen2.5:7b") or "qwen2.5:7b",
            base_url=_get_str("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
            timeout_seconds=_get_float("OLLAMA_TIMEOUT_SECONDS", 120.0),
            max_days=_get_int("ITINERARY_MAX_DAYS", 5),
            max_places_in_prompt=_get_int("ITINERARY_MAX_PLACES", 25),
        )

        return cls(providers=providers, places=places, ollama=ollama)


_config_cache: Optional[AppConfig] = None


def get_config(refresh: bool = False) -> AppConfig:
    """Kembalikan konfigurasi aplikasi (di-cache agar murah dipanggil)."""
    global _config_cache
    if _config_cache is None or refresh:
        _config_cache = AppConfig.from_env()
    return _config_cache
