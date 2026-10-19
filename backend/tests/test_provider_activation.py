"""Pengujian aktivasi provider eksternal (Travelpayouts & Google Places).

Fokus: kode membaca kunci dari konfigurasi (yang dimuat dari ``.env``), dan
berperilaku jujur baik saat kunci diisi maupun dikosongkan — tidak pernah
mengarang data. Foto Google tidak boleh membocorkan API key ke browser.
"""

import asyncio
import importlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.config import AppConfig, PlacesConfig, ProviderConfig
from src.database.connection import DatabaseConnection
from src.database.dal import DataAccessLayer
from src.database.encryption import EncryptionManager
from src.database.models import Place
from src.http_client import HttpError
from src.places.google_places import GooglePlacesClient
from src.places.mapping import place_to_ui
from src.providers.registry import providers_health

BACKEND_ROOT = Path(__file__).resolve().parents[1]
GOOGLE_PHOTO = "https://places.googleapis.com/v1/places/abc/photos/xyz/media?key=SECRET"


# --------------------------------------------------------------------------
# Konfigurasi: kunci kosong vs terisi
# --------------------------------------------------------------------------


def test_provider_config_gating():
    assert ProviderConfig(travelpayouts_token="").travelpayouts_enabled is False
    assert ProviderConfig(travelpayouts_token="tok").travelpayouts_enabled is True


def test_places_config_gating():
    assert PlacesConfig(google_places_api_key="").google_enabled is False
    assert PlacesConfig(google_places_api_key="key123").google_enabled is True


def test_providers_health_mencerminkan_kunci():
    kosong = providers_health(AppConfig(providers=ProviderConfig()))
    flights_kosong = next(p for p in kosong if p["name"] == "travelpayouts_flights")
    assert flights_kosong["configured"] is False

    terisi = providers_health(
        AppConfig(providers=ProviderConfig(travelpayouts_token="tok"))
    )
    flights_terisi = next(p for p in terisi if p["name"] == "travelpayouts_flights")
    assert flights_terisi["configured"] is True


def test_tidak_ada_provider_harga_hotel():
    """Harga hotel tidak mungkin lagi: Hotellook ditutup, tanpa pengganti.

    Hanya tersisa provider tautan (deep link) tanpa harga — supaya health tidak
    pernah menyiratkan harga hotel tersedia.
    """
    providers = providers_health(
        AppConfig(providers=ProviderConfig(travelpayouts_token="tok"))
    )
    names = {p["name"] for p in providers}
    assert "travelpayouts_hotels" not in names

    hotel_providers = [p for p in providers if p["kind"] == "hotel"]
    assert [p["name"] for p in hotel_providers] == ["deep_link_hotel"]


def test_config_dibaca_dari_environment(monkeypatch):
    """``AppConfig.from_env`` membaca nama variabel yang didokumentasikan."""
    monkeypatch.setenv("TRAVELPAYOUTS_TOKEN", "tok-dari-env")
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "key-dari-env")
    cfg = AppConfig.from_env()

    assert cfg.providers.travelpayouts_token == "tok-dari-env"
    assert cfg.providers.travelpayouts_enabled is True
    assert cfg.places.google_places_api_key == "key-dari-env"
    assert cfg.places.google_enabled is True


# --------------------------------------------------------------------------
# Google Places: kunci kosong -> tidak memanggil; error -> {} (tanpa karangan)
# --------------------------------------------------------------------------


class FailingHttp:
    async def post_json(self, url, json_body=None, headers=None, **kwargs):
        raise HttpError("HTTP 403", status=403)


def test_google_nonaktif_tidak_memanggil_jaringan():
    client = GooglePlacesClient(PlacesConfig(google_places_api_key=""), FailingHttp())
    assert client.enabled is False
    assert asyncio.run(client.search_place("Candi Borobudur")) == {}


def test_google_gagal_mengembalikan_kosong_tanpa_karangan():
    client = GooglePlacesClient(PlacesConfig(google_places_api_key="key"), FailingHttp())
    assert client.enabled is True
    assert asyncio.run(client.search_place("Candi Borobudur")) == {}
    status = client.status(ok=False, error="HTTP 403")
    assert status["ok"] is False and status["configured"] is True


# --------------------------------------------------------------------------
# Foto Google tidak diekspos langsung (API key tidak bocor ke browser)
# --------------------------------------------------------------------------


def _google_place() -> Place:
    return Place(
        place_key="google:abc",
        destination_norm="yogyakarta",
        category="attraction",
        name="Candi Borobudur",
        photo_url=GOOGLE_PHOTO,
    )


def test_place_to_ui_mengalihkan_foto_google_ke_proxy():
    ui = place_to_ui(_google_place())
    assert ui["image_url"] == "/api/places/photo?key=google%3Aabc"
    assert "SECRET" not in str(ui["image_url"])
    assert ui["place_key"] == "google:abc"


def test_place_to_ui_biarkan_foto_osm_apa_adanya():
    place = Place(
        place_key="osm:way/9",
        destination_norm="yogyakarta",
        category="attraction",
        name="Tugu",
        photo_url="https://upload.wikimedia.org/contoh.jpg",
    )
    assert place_to_ui(place)["image_url"] == "https://upload.wikimedia.org/contoh.jpg"


# --------------------------------------------------------------------------
# DAL: ambil tempat per place_key
# --------------------------------------------------------------------------


def _build_dal(tmp_path) -> DataAccessLayer:
    connection = DatabaseConnection(str(tmp_path / "provider_test.db"))
    connection.initialize_schema()
    return DataAccessLayer(connection, EncryptionManager(key_path=str(tmp_path / ".key")))


def test_dal_get_place_by_key(tmp_path):
    dal = _build_dal(tmp_path)
    dal.upsert_places([_google_place()])

    found = dal.get_place_by_key("google:abc")
    assert found is not None and found.name == "Candi Borobudur"
    assert dal.get_place_by_key("google:tidak-ada") is None


# --------------------------------------------------------------------------
# Endpoint proxy foto
# --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def main_module(tmp_path_factory):
    runtime_dir = tmp_path_factory.mktemp("backend_runtime_provider")
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))
    existing = sys.modules.get("src.main")
    if existing is not None:
        return existing
    previous_cwd = os.getcwd()
    os.chdir(runtime_dir)
    try:
        return importlib.import_module("src.main")
    finally:
        os.chdir(previous_cwd)


def test_photo_tanpa_tempat_404(main_module, monkeypatch):
    monkeypatch.setattr(main_module.dal, "get_place_by_key", lambda key: None)
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(main_module.get_place_photo("osm:node/1"))
    assert excinfo.value.status_code == 404


def test_photo_sumber_bukan_google_400(main_module, monkeypatch):
    place = SimpleNamespace(place_key="osm:node/1", photo_url="https://example.com/a.jpg")
    monkeypatch.setattr(main_module.dal, "get_place_by_key", lambda key: place)
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(main_module.get_place_photo("osm:node/1"))
    assert excinfo.value.status_code == 400


def test_photo_disukses_lewat_server(main_module, monkeypatch):
    monkeypatch.setattr(main_module.dal, "get_place_by_key", lambda key: _google_place())

    class FakeHttp:
        async def get_bytes(self, url, timeout_seconds=None):
            assert "key=SECRET" in url  # kunci dipakai di sisi server
            return b"\xff\xd8\xff-gambar", "image/jpeg"

    monkeypatch.setattr(main_module.cache_fetcher.service, "http", FakeHttp())
    response = asyncio.run(main_module.get_place_photo("google:abc"))

    assert response.media_type == "image/jpeg"
    assert response.body == b"\xff\xd8\xff-gambar"
    assert b"SECRET" not in response.body  # key tidak ikut terkirim ke browser


def test_photo_gagal_ambil_502_tanpa_bocor_key(main_module, monkeypatch):
    monkeypatch.setattr(main_module.dal, "get_place_by_key", lambda key: _google_place())

    class BoomHttp:
        async def get_bytes(self, url, timeout_seconds=None):
            raise HttpError("HTTP 403")

    monkeypatch.setattr(main_module.cache_fetcher.service, "http", BoomHttp())
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(main_module.get_place_photo("google:abc"))
    assert excinfo.value.status_code == 502
    assert "SECRET" not in str(excinfo.value.detail)
