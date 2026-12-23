"""Unit test untuk fallback gambar gratis Wikipedia/Wikimedia Commons."""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from src.config import PlacesConfig
from src.database.connection import DatabaseConnection
from src.database.dal import DataAccessLayer
from src.database.encryption import EncryptionManager
from src.database.models import Place
from src.http_client import HttpError
from src.places.mapping import place_image_url
from src.places.service import PlacesService
from src.places.wikimedia import WikimediaClient


class StubWikiHttp:
    def __init__(self, responses=None, error=None):
        self.responses = responses or []
        self.error = error
        self.calls = []

    async def get_json(self, url, params=None, headers=None, timeout_seconds=None):
        self.calls.append((url, dict(params or {})))
        if self.error:
            raise self.error
        if self.responses:
            return self.responses.pop(0)
        return {}


class TestWikimediaClient:
    def test_resolves_wikimedia_commons_file_tag(self):
        http = StubWikiHttp(
            responses=[
                {
                    "query": {
                        "pages": {
                            "1": {
                                "imageinfo": [
                                    {
                                        "mime": "image/jpeg",
                                        "thumburl": "https://upload.wikimedia.org/prambanan.jpg",
                                    }
                                ]
                            }
                        }
                    }
                }
            ]
        )
        client = WikimediaClient(http)
        url = asyncio.run(
            client.search_image("Candi Prambanan", commons_tag="File:Prambanan.jpg")
        )
        assert url == "https://upload.wikimedia.org/prambanan.jpg"
        assert "commons.wikimedia.org" in http.calls[0][0]

    def test_resolves_osm_wikidata_tag_to_the_linked_commons_image(self):
        thumb = "https://upload.wikimedia.org/wikipedia/commons/thumb/1/12/Place.jpg/330px-Place.jpg"
        http = StubWikiHttp(responses=[
            {"claims": {"P18": [
                {"rank": "deprecated", "mainsnak": {"datavalue": {"value": "Old.jpg"}}},
                {"rank": "normal", "mainsnak": {"datavalue": {"value": "Place.jpg"}}},
            ]}},
            {"query": {"pages": {"1": {"imageinfo": [{"mime": "image/jpeg", "thumburl": thumb}]}}}},
        ])
        result = asyncio.run(WikimediaClient(http).search_image("Place", wikidata_tag="Q42"))
        assert result == thumb
        assert http.calls[0][1]["property"] == "P18"
        assert http.calls[1][1]["titles"] == "File:Place.jpg"
        assert http.calls[1][1]["iiurlwidth"] == 330

    def test_resolves_wikipedia_tag(self):
        http = StubWikiHttp(
            responses=[
                {
                    "query": {
                        "pages": {
                            "10": {
                                "title": "Candi Borobudur",
                                "thumbnail": {
                                    "source": "https://upload.wikimedia.org/borobudur_800.jpg"
                                },
                            }
                        }
                    }
                }
            ]
        )
        client = WikimediaClient(http)
        url = asyncio.run(
            client.search_image("Candi Borobudur", wikipedia_tag="id:Candi Borobudur")
        )
        assert url == "https://upload.wikimedia.org/borobudur_800.jpg"
        assert "id.wikipedia.org" in http.calls[0][0]
        assert http.calls[0][1]["titles"] == "Candi Borobudur"

    def test_falls_back_to_commons_search_and_skips_non_photo_mime(self):
        http = StubWikiHttp(
            responses=[
                {"query": {"pages": {}}},  # id.wikipedia search empty
                {"query": {"pages": {}}},  # en.wikipedia search empty
                {
                    "query": {
                        "pages": {
                            "1": {
                                "index": 1,
                                "title": "File:Gudeg map.svg",
                                "imageinfo": [
                                    {
                                        "mime": "image/svg+xml",
                                        "url": "https://upload.wikimedia.org/map.svg",
                                    }
                                ],
                            },
                            "2": {
                                "index": 2,
                                "title": "File:Gudeg Yu Djum Yogyakarta.jpg",
                                "imageinfo": [
                                    {
                                        "mime": "image/jpeg",
                                        "thumburl": "https://upload.wikimedia.org/gudeg.jpg",
                                    }
                                ],
                            },
                        }
                    }
                },
            ]
        )
        client = WikimediaClient(http)
        url = asyncio.run(client.search_image("Gudeg Yu Djum", destination="yogyakarta"))
        assert url == "https://upload.wikimedia.org/gudeg.jpg"
        assert len(http.calls) == 3

    def test_http_error_returns_none_gracefully(self):
        client = WikimediaClient(StubWikiHttp(error=HttpError("timeout")))
        url = asyncio.run(client.search_image("Pantai Kuta", destination="bali"))
        assert url is None


def test_restaurant_initial_and_branch_must_match_the_photo_title():
    assert not WikimediaClient.title_matches("Rumah Makan A", "File:Rumah Makan B.jpg")
    assert not WikimediaClient.title_matches("Gudeg Yu Djum 2", "File:Gudeg Yu Djum 1.jpg")
    assert not WikimediaClient.title_matches("Warung", "File:Warung lain.jpg")
    assert WikimediaClient.title_matches("Meliá Purosani", "File:Melia_Purosani_Yogyakarta.jpg")


def test_emblem_flag_and_logo_files_are_never_place_photos():
    assert WikimediaClient.is_non_photo_file("File:Yogyakarta Sultanate Emblem.svg")
    assert WikimediaClient.is_non_photo_file("File:Flag of Pakualaman.svg")
    assert WikimediaClient.is_non_photo_file("File:McDonald's Golden Arches.svg")
    assert not WikimediaClient.is_non_photo_file("File:Gudeg Yu Djum Yogyakarta.jpg")


def test_wikidata_logo_claim_is_rejected_and_next_claim_used():
    # P18 bisa berisi lambang (mis. entitas kesultanan). Foto seperti itu harus
    # dilewati, bukan dipasangkan ke tempat.
    http = StubWikiHttp(responses=[
        {"claims": {"P18": [
            {"rank": "normal", "mainsnak": {"datavalue": {"value": "Yogyakarta Sultanate Emblem.svg"}}},
            {"rank": "normal", "mainsnak": {"datavalue": {"value": "Mandala Majapahit UGM.jpg"}}},
        ]}},
        {"query": {"pages": {"1": {"title": "File:Mandala Majapahit UGM.jpg",
                                   "imageinfo": [{"mime": "image/jpeg", "thumburl": "https://upload.wikimedia.org/mandala.jpg"}]}}}},
    ])
    result = asyncio.run(WikimediaClient(http).search_image("Mandala Majapahit UGM", wikidata_tag="Q1"))
    assert result == "https://upload.wikimedia.org/mandala.jpg"
    # Hanya file kedua yang diambil; yang pertama (lambang) dilewati tanpa request.
    assert http.calls[1][1]["titles"] == "File:Mandala Majapahit UGM.jpg"


def test_wikipedia_tag_for_a_different_subject_is_ignored():
    # Tag wikipedia menunjuk artikel lain -> pencarian judul itu tidak dipakai.
    http = StubWikiHttp(responses=[
        {"query": {"pages": {}}},  # pencarian id.wikipedia
        {"query": {"pages": {}}},  # pencarian en.wikipedia
        {"query": {"pages": {}}},  # commons
    ])
    asyncio.run(WikimediaClient(http).search_image("Gunung Adeng", wikipedia_tag="id:Gunung Kerinci"))
    assert all(call[1].get("titles") != "Gunung Kerinci" for call in http.calls)


def test_generic_name_does_not_trigger_a_free_text_image_search():
    # "Garden Cafe" terlalu umum: jangan cari gambar bebas sama sekali.
    http = StubWikiHttp()
    url = asyncio.run(WikimediaClient(http).search_image("Garden Cafe", destination="yogyakarta"))
    assert url is None
    assert http.calls == []


def test_photo_from_another_city_is_rejected():
    assert WikimediaClient.mentions_other_city(
        "File:Sukorambi Botanical Garden, Jember, 2014.jpg", "yogyakarta"
    )
    assert not WikimediaClient.mentions_other_city(
        "File:Taman Sari Yogyakarta.jpg", "yogyakarta"
    )


def test_cached_generic_filename_cannot_identify_a_different_mountain():
    place = SimpleNamespace(
        name="Gunung Mengandang",
        photo_url="https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Gunung_Bromo.jpg/330px-Gunung_Bromo.jpg",
        raw_json="{}",
    )
    assert place_image_url(place) is None
    place.photo_url = "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Gunung_Mengandang.jpg/330px-Gunung_Mengandang.jpg"
    assert place_image_url(place) == place.photo_url


def test_cached_emblem_is_never_shown_as_a_place_photo():
    place = SimpleNamespace(
        name="Mandala Majapahit UGM",
        photo_url="https://thumb.wikimedia.org/wikipedia/commons/thumb/8/83/Yogyakarta_Sultanate_Hamengkubhuwono_X_Emblem.svg/960px-Yogyakarta_Sultanate_Hamengkubhuwono_X_Emblem.svg.png",
        raw_json='{"wikidata": "Q115805683"}',
    )
    assert place_image_url(place) is None


def test_cached_photo_from_another_city_is_not_shown():
    place = SimpleNamespace(
        name="Garden Cafe",
        destination_norm="yogyakarta",
        photo_url="https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9b/Sukorambi_Botanical_Garden%2C_Jember%2C_2014-01-20_02.jpg/960px-Sukorambi_Botanical_Garden%2C_Jember%2C_2014-01-20_02.jpg",
        raw_json="{}",
    )
    assert place_image_url(place) is None


class TestPlacesServiceWikimediaFallback:
    def test_enriches_cached_places_without_photo_once_with_cooldown(self, tmp_path: Path):
        conn = DatabaseConnection(str(tmp_path / "test.db"))
        conn.initialize_schema()
        dal = DataAccessLayer(conn, EncryptionManager(key_path=str(tmp_path / ".key")))
        future = (datetime.now() + timedelta(days=10)).isoformat()
        dal.upsert_places(
            [
                Place(
                    place_key="osm:node/1",
                    destination_norm="yogyakarta",
                    category="attraction",
                    name="Taman Sari",
                    lat=-7.81,
                    lon=110.35,
                    raw_json='{"wikipedia": "id:Taman Sari Yogyakarta"}',
                    expires_at=future,
                ),
                Place(
                    place_key="osm:node/2",
                    destination_norm="yogyakarta",
                    category="culinary",
                    name="Bakpia Pathok",
                    lat=-7.79,
                    lon=110.36,
                    photo_url="https://existing.example/bakpia.jpg",
                    expires_at=future,
                ),
            ]
        )

        http = StubWikiHttp(
            responses=[
                {
                    "query": {
                        "pages": {
                            "5": {
                                "title": "Taman Sari Yogyakarta",
                                "thumbnail": {
                                    "source": "https://upload.wikimedia.org/Taman_Sari_Yogyakarta.jpg"
                                }
                            }
                        }
                    }
                }
            ]
        )
        cfg = SimpleNamespace(
            places=PlacesConfig(
                google_places_api_key="",
                user_agent="TravelOS-Test/1.0",
            )
        )
        service = PlacesService(dal=dal, config=cfg, http=http)
        # Tandai kategori sudah pernah diambil agar get_places memakai jalur
        # cache segar (bukan menembak Overpass/Nominatim yang tidak di-stub).
        service._mark_category_fetched("yogyakarta", "attraction")
        service._mark_category_fetched("yogyakarta", "culinary")

        # Panggilan pertama: Taman Sari belum punya foto -> diperkaya via Wikimedia.
        first = asyncio.run(service.get_places("Yogyakarta"))
        assert first.attractions[0]["image_url"] == "https://upload.wikimedia.org/Taman_Sari_Yogyakarta.jpg"
        assert first.culinary[0]["image_url"] == "https://existing.example/bakpia.jpg"
        assert len(http.calls) == 1

        # Panggilan kedua: semua sudah punya foto + cooldown aktif -> 0 panggilan jaringan.
        second = asyncio.run(service.get_places("Yogyakarta"))
        assert second.attractions[0]["image_url"] == "https://upload.wikimedia.org/Taman_Sari_Yogyakarta.jpg"
        assert len(http.calls) == 1


def test_one_photo_shared_by_different_places_is_dropped_for_all(tmp_path: Path):
    conn = DatabaseConnection(str(tmp_path / "dedupe.db"))
    conn.initialize_schema()
    dal = DataAccessLayer(conn, EncryptionManager(key_path=str(tmp_path / ".key")))
    future = (datetime.now() + timedelta(days=10)).isoformat()
    shared = "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/KFC_Paraparaumu_154510.jpg/330px-KFC_Paraparaumu_154510.jpg"
    dal.upsert_places([
        Place(place_key="osm:node/1", destination_norm="yogyakarta", category="culinary",
              name="KFC", lat=-7.79, lon=110.36, photo_url=shared, expires_at=future),
        Place(place_key="osm:node/2", destination_norm="yogyakarta", category="culinary",
              name="KFC Malioboro", lat=-7.80, lon=110.37, photo_url=shared, expires_at=future),
        Place(place_key="osm:node/3", destination_norm="yogyakarta", category="culinary",
              name="Warung Tegal", lat=-7.81, lon=110.38,
              photo_url="https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/Warung_Tegal.jpg/330px-Warung_Tegal.jpg",
              expires_at=future),
    ])
    cfg = SimpleNamespace(places=PlacesConfig(google_places_api_key="", user_agent="TravelOS-Test/1.0"))
    service = PlacesService(dal=dal, config=cfg, http=StubWikiHttp())
    result = asyncio.run(service.get_places("Yogyakarta"))
    by_key = {item["place_key"]: item for item in result.culinary}
    # Foto yang sama untuk dua tempat berbeda tidak bisa mewakili keduanya.
    assert by_key["osm:node/1"]["image_url"] is None
    assert by_key["osm:node/2"]["image_url"] is None
    # Foto unik tetap ditampilkan.
    assert by_key["osm:node/3"]["image_url"].endswith("Warung_Tegal.jpg")
    # Pembersihan juga tersimpan di database, bukan hanya di respons.
    stored = {p.place_key: p.photo_url for p in dal.get_places("yogyakarta", ["culinary"])}
    assert stored["osm:node/1"] is None
    assert stored["osm:node/3"].endswith("Warung_Tegal.jpg")
