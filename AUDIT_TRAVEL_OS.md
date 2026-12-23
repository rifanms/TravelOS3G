# AUDIT KERUSAKAN — TRAVEL OS

> Status: **LAPORAN DIAGNOSIS (READ-ONLY)**. Tidak ada kode yang diubah.
> Basis audit: pembacaan langsung file di repo ini (`backend/`, `frontend/`) + log yang ada.

---

## RINGKASAN EKSEKUTIF (jujur, tanpa bumbu)

Dua fitur yang Anda anggap "rusak" sebenarnya punya akar masalah yang **berbeda**:

1. **Aggregator tiket "real-time" tidak pernah melakukan scraping.** Seluruh hasil
   berasal dari **katalog hardcoded** di dalam kode. Tidak ada satu pun sumber
   eksternal yang tersambung. Sistem bahkan secara eksplisit menandai dirinya
   `scrape_success = False` / `external_source_verified = False`
   (`backend/src/scraper/orchestrator.py:86-89`).
2. **Sistem rekomendasi memang "ngawur"** karena hanya mengenal **6 kota**
   hardcoded. Untuk kota lain, ia **mengarang nama generik palsu**
   (mis. `"Grand Hotel X"`, `"Pusat Kuliner Khas X"`) dan menampilkan sebagai
   rekomendasi seolah-olah nyata (`backend/src/offline_cache/indonesia_catalog.py:614-677`).
3. Infrastruktur scraping (Playwright + stealth) **ada tapi mati** — tidak pernah
   di-instansiasi/dijalankan oleh orchestrator, dan fallback-nya berisi harga
   **USD palsu** ("Grand Hotel $120").

Ini bukan "sedikit modifikasi". Ini masalah arsitektur: lapisan data live
**belum ada** dan saat ini digantikan data statis di banyak tempat.

---

## 1. 🔍 DIAGNOSIS KERUSAKAN

### 1A. Fitur Aggregator Tiket "Real-time" (gejala: ERROR / tidak live)

| # | Komponen / File | Jenis Kesalahan | Penyebab Utama |
|---|---|---|---|
| A1 | `backend/src/scraper/orchestrator.py:64-106` | **No live source / data statis** | `scrape_transportation()` memanggil `IndonesianTransportService.search_transport()` yang isinya list hardcoded. Lalu hasilnya **dipaksa** `scrape_success=False`, `external_source_verified=False`. Tidak ada `await` ke scraper nyata. |
| A2 | `backend/src/scraper/transport_scrapers.py:137-371` | **Hardcoded catalog** | Harga/jadwal kereta & pesawat adalah angka literal di kode (Gajayana 620000, AirAsia 720000, dst.). Tidak diambil dari mana pun. |
| A3 | `backend/src/scraper/base_scraper.py`, `flight_scrapers.py`, `hotel_scrapers.py` | **Dead code / tidak terpakai** | Kelas `KayakFlightScraper`, `SkyscannerFlightScraper`, `BookingHotelScraper`, dll. **tidak pernah di-import** oleh `orchestrator.py`. `BaseScraper.initialize()` juga tidak pernah dipanggil → `_create_stealth_page()` akan langsung `raise RuntimeError("Browser not initialized")` kalau dipakai. |
| A4 | `backend/src/scraper/flight_scrapers.py:76-86`, `hotel_scrapers.py:78-87` | **Data palsu (USD)** | Fallback mengembalikan `"Grand Hotel" $120`, `"City Inn" $95`, `"Delta" $350` — bukan IDR, bukan rute Indonesia. Ini tepat jenis "abracadabra" yang harus dibuang. |
| A5 | `backend/src/offline_cache/fetcher.py:108` | **Runtime ERROR (terbukti di log)** | `v.cached_at.isoformat()` gagal: dari SQLite `cached_at` bertipe `str`, bukan `datetime`. Log backend: `ERROR:src.offline_cache.fetcher:Error getting cached venues: 'str' object has no attribute 'isoformat'`. Ditelan `except` → fallback catalog. |
| A6 | `backend/src/ai/ollama_client.py:9-12` | **Import keras → backend bisa gagal boot** | `import ollama` ada di luar try, dan `raise ImportError("ollama-python not installed")` **saat import modul**. Karena `main.py:20` mengimpor `ItineraryService` saat startup, **seluruh backend gagal start** kalau paket `ollama` tidak terpasang → frontend menerima **502 "Backend tidak terjangkau"**. Ini kandidat kuat "hasil selalu ERROR". |
| A7 | `frontend/app/api/tickets/search/route.ts:196` | **Timeout 4 detik terlalu pendek** | `/api/search` backend melakukan tulis DB + fetch venue cache; bila lewat 4s → `AbortController` → dianggap backend offline → jatuh ke local engine (tetap data statis). Bukan error fatal, tapi menyembunyikan masalah nyata. |
| A8 | `frontend/app/lib/trainValidator.ts` + `frontend/app/data/kaiRoutes.ts` | **Duplikasi logika & sumber statis kedua** | Frontend punya database KAI sendiri yang **harga literal** dan meng-override data backend (`results/page.tsx:128` memanggil `sanitizeAndValidateTrainList` lagi). Dua sumber kebenaran → rawan tidak konsisten. |
| A9 | `backend/src/ai/ollama_client.py:43-50` | **`except:` kosong** | `check_availability()` menelan semua error → selalu balik `False` tanpa jejak, membuat diagnosis Ollama mustahil. |

> **Catatan CORS (jujur):** CORS **bukan** akar masalah di proyek ini. Frontend sudah
> memakai proxy sisi server (`backend.ts` + route handler), jadi request tidak
> memanggil backend lintas-origin dari browser. Backend juga sudah `allow_origins=["*"]`.
> Jadi jangan buang waktu mengejar CORS.

### 1B. Fitur Rekomendasi Dinamis (gejala: NGAWUR / statis)

| # | Komponen / File | Jenis Kesalahan | Penyebab Utama |
|---|---|---|---|
| B1 | `backend/src/offline_cache/indonesia_catalog.py:614-677` | **Fabricated fallback** | `get_city_data()` hanya punya 6 key: `bali, yogyakarta, bandung, surabaya, jakarta, malang`. Kota lain → template generik yang **mengarang** `"Alun-Alun & Landmark Kota X"`, `"Wisata Alam & Panorama X"`, `"Grand Hotel X"`, `"Santika Hotel X"`, lengkap dengan harga & rating palsu. Inilah "ngawur". |
| B2 | `backend/main.py:613-643` | **Itinerary tidak memakai scraper/cache** | Endpoint `/api/itinerary/generate` memanggil `get_city_data()` langsung → **selalu katalog statis**, mengabaikan `cache_fetcher` dan scraper. Tiap kota yang sama → hasil identik selamanya. |
| B3 | `backend/main.py:706-809` | **Timeline hardcoded 2 hari** | Array `days` selalu berisi **2 hari** apa pun `dateFrom`/`dateTo`. Trip 7 hari tetap menampilkan 2 hari. Struktur kegiatan juga template, bukan hasil generasi. |
| B4 | `backend/src/ai/rag_controller.py:11-13,31-34` | **Key mismatch RAG** | Prompt membaca `scraped_data['transport']` & `['venues']`, tetapi pemanggil (`main.py:652-656`) mengirim `{'hotels','attractions','culinary'}`. Akibatnya bagian **Transport & Venues kosong**, dan `validate_response()` mengecek key `'venues'` yang tidak pernah ada → validasi aneh/berulang. Data wisata & kuliner **tidak pernah masuk ke prompt AI**. |
| B5 | `backend/main.py:670-703` | **"AI itinerary" sering template** | Jika Ollama tidak aktif **atau** validasi gagal, output = **teks template statis** yang di-hardcode. Jadi label "Itinerary AI" sering tidak benar. |
| B6 | `backend/main.py:113-216` + `get_photo_for_item()` | **Foto via fuzzy string match** | Foto ditentukan `DESTINATION_PHOTO_MAP` + pencocokan substring nama. Kota yang tak terdaftar (mis. Semarang, Medan, Makassar) → foto fallback generik **tidak berhubungan** dengan tempatnya. |
| B7 | `backend/src/ai/itinerary_service.py:18-53` | **Retry tidak deterministik** | Saat validasi gagal, prompt hanya di-`replace('strict','EXTREMELY strict')` (String.replace, bukan variabel template) — perbaikan prompt tidak nyata; validasi masih gagal. |

### 1C. Bug pendukung lain (bukan error fitur utama, tapi nyata)

| # | File | Masalah |
|---|---|---|
| C1 | `frontend/app/layout.tsx:1` | **Hydration error** (terbukti di `dev_err.log`): ada **whitespace text node** di antara `<html ...>` dan `<body>` pada file satu-baris. React: *"whitespace text nodes cannot be a child of `<html>`"* → *"Hydration failed because the server rendered text didn't match the client"*. |
| C2 | `frontend/app/results/page.tsx:131` | `attractions = data.attractions || data.venues` — mencampur dua entitas berbeda (venue DB vs attraction) sehingga bisa menampilkan item "Kuliner: ..." di tab Tempat Wisata. |
| C3 | `frontend/app/page.tsx:52` vs `app/search/page.tsx:30` | Dua jalur berbeda (`/api/search` vs `/api/tickets/search`) untuk hal yang sama → perilaku & bentuk data bisa tidak konsisten. |
| C4 | `frontend/app/results/page.tsx:36-47` | Hasil diambil dari `sessionStorage`; refresh/berbagi link → "Belum Ada Data Pencarian". Tidak ada deep-link/URL state. |
| C5 | `backend/main.py:239-352` vs `437-504` | Ada **dua** implementasi pencarian tiket (`/api/search` dan `/api/tickets/search`) dengan logika berbeda; `simulated_ticket_response()` hanya dipakai di salah satunya. |

---

## 2. ⚠️ PENGUJIAN LOGIKA & ALUR DATA (Data Flow Analysis)

### 2A. Alur yang benar SEHARUSNYA
```
User input (kota tujuan)
  → Next.js route handler (proxy, hindari CORS)   [/api/tickets/search atau /api/search]
  → Backend FastAPI /api/search
  → ScraperOrchestrator  → [Adapter per-provider PARALEL]  ← ❌ TIDAK ADA
  → Normalisasi + validasi + provenance
  → Simpan harga ke SQLite (price history)
  → Response { trains, flights, hotels, attractions, culinary }
  → Results page render + tanda sumber data
```

### 2B. Alur yang SEBENARNYA terjadi (di mana kejanggalannya)

```
User pilih kota tujuan (mis. "Semarang")
  │
  ├─► app/page.tsx:52  POST /api/search          (atau app/search → /api/tickets/search)
  │        │
  │        └─► Next route → fetch backend /api/search (timeout 4s)
  │                  │
  │                  ├─► ScraperOrchestrator.scrape_transportation()
  │                  │      └─► IndonesianTransportService.search_transport()
  │                  │            └─► _generate_train_tickets()/_generate_flight_tickets()
  │                  │                  ⚠️ LIST HARDCODED — bukan hasil apa pun
  │                  │            └─► hasil dipaksa scrape_success=False
  │                  │
  │                  ├─► scrape_hotels() → get_city_data()   ⚠️ KATALOG STATIS
  │                  │
  │                  ├─► cache_fetcher.is_cache_fresh / fetch_and_cache_destination
  │                  │      └─► DAL.get_venues_by_destination()
  │                  │            └─► ❌ ERROR 'str'.isoformat()  (A5) → fallback katalog
  │                  │
  │                  └─► get_detailed_recommendations() → get_city_data()
  │                         ├─ kota dikenal  → data hardcoded 6 kota
  │                         └─ kota tak dikenal → ⚠️ NAMA GENERIK PALSU (B1)  ← "ngawur"
  │
  ├─► (alternatif) app/search → /api/tickets/search
  │        ├─ fetch backend (timeout 4s); kalau gagal → local engine statis
  │        ├─ validatedTrains = sanitizeAndValidateTrainList(...)  ⚠️ validasi ULANG
  │        └─ flights lokal dari generateDomesticFlights()  ⚠️ harga literal
  │
  └─► /results : sessionStorage → sanitizeAndValidateTrainList() LAGI
         ├─ attractions = data.attractions || data.venues   (C2)
         └─ render dengan banner "Data SIMULASI"
```

### 2C. Titik kejanggalan kunci (ringkas)
- **Tidak ada satu pun pemanggilan jaringan nyata** ke provider tiket/hotel di jalur aktif.
- **Dua sumber kebenaran** (backend katalog + frontend `kaiRoutes.ts`) yang bisa berbeda.
- **RAG menerima data yang salah format** (key mismatch) sehingga AI tak pernah melihat attraction/culinary.
- **Kota di luar 6 kota** mendapat data karangan → inilah akar "rekomendasi ngawur".
- **Error yang terlihat** paling mungkin berasal dari: (a) backend gagal boot karena `import ollama` (A6), atau (b) error venue `isoformat` (A5) yang muncul di log.

### 2D. Yang sudah BAGUS dan harus dipertahankan
- Sistem **provenance** (`data_source`, `is_simulated`, `source_verified`) — jujur dan
  konsisten menandai data simulasi. Pertahankan pola ini untuk data live nanti.
- **Pola proxy server-side** (menghindari CORS) sudah tepat.
- **Struktur adapter** (`BaseScraper`, `HotelScraper`, `FlightScraper`) sudah ada
  kerangkanya — tinggal dihidupkan/diganti dengan provider resmi.
- Ada **test** (`backend/tests`, `frontend/tests`) untuk provenance — bagus sebagai jaring pengaman.

---

## 3. 🛠️ REKOMENDASI PERBAIKAN BERTAHAP (Action Plan)

> Prinsip: **jangan pernah menampilkan harga/nama/rating yang tidak berasal dari
> sumber nyata.** Lebih baik tampilkan "data tidak tersedia" daripada data karangan.

### FASE 0 — Stabilkan dulu (murah, cepat, tanpa sumber data baru)
0.1 Perbaiki `ollama_client.py` agar **tidak menggagalkan import backend** saat
    paket/`Ollama` tidak ada (degradasi anggun + log jelas).
0.2 Perbaiki `fetcher.py:108`: tangani `cached_at` bertipe `str` **dan** `None`
    (parse/`str()` aman). Hapus error log yang mengotori output.
0.3 Perbaiki hydration error `layout.tsx` (hapus text node whitespace di `<html>`).
0.4 Hapus/karantina semua **fallback USD palsu** (`flight_scrapers.py`,
    `hotel_scrapers.py`) — ganti dengan daftar kosong + status "provider tidak tersedia".

### FASE 1 — Hidupkan Aggregator Tiket dengan **sumber resmi** (bukan scraping agresif)
Pilihan arsitektur (urut dari paling disarankan):

- **Opsi A (Direkomendasikan) — Aggregator API resmi:**
  - Penerbangan: **Amadeus Self-Service (Flight Offers Search)**, **Duffel**,
    atau **Travelpayouts/Aviasales Data API**.
  - Hotel: **Amadeus Hotel Search**, **Duffel Stays**, atau **Travelpayouts Hotels**.
  - Kereta Indonesia: **tidak ada API publik resmi KAI** → gunakan mitra/affiliate,
    atau tampilkan **link intent** ke KAI Access/Tiket.com (bukan mengklaim harga live).
  - Catatan jujur: sebagian butuh API key & ada kuota/biaya → bertentangan dengan
    prinsip "tanpa biaya API bulanan" di `prompt-travel-app.md`. Ini **trade-off nyata**
    yang harus Anda putuskan.

- **Opsi B — Scraping lokal (Playwright) yang sadar risiko:**
  - Traveloka/Tiket.com/Booking/Agoda/Kayak memakai **anti-bot** (Cloudflare,
    DataDome, perilaku headless). `playwright-stealth` saja **tidak cukup** dan
    **melanggar ToS** banyak situs. `requirements.txt` juga mencatat
    `playwright-stealth` tidak tersedia di PyPI → stealth saat ini nonaktif.
  - Bila tetap dipilih: butuh sesi nyata, rotasi proxy residensial, cache agresif,
    `robots.txt`, dan **rate limit sopan**; hasil tetap rapuh saat HTML berubah.

- **Opsi C — "Provider adapter" + provenance (wajib di A maupun B):**
  ```
  src/providers/
    base.py            # interface: async search(...) -> List[Offer], health()
    amadeus.py | duffel.py | travelpayouts.py | (opsional) playwright_*.py
    registry.py        # kumpulkan provider yang aktif + timeout per-provider
  ```
  Jalankan paralel dengan `asyncio.gather(..., return_exceptions=True)` +
  `asyncio.wait_for` per-provider. Provider gagal **tidak** menggagalkan seluruh
  respons; hasil ditandai `provider`, `fetched_at`, `is_simulated=False`.

- **Konsolidasi:** hapus duplikasi `kaiRoutes.ts` (frontend) **atau** jadikan
  backend satu-satunya sumber; frontend hanya mem-format. Hilangkan pemrosesan ganda.

### FASE 2 — Rekomendasi Dinamis dengan data nyata
- Ganti `indonesia_catalog.py` sebagai **sumber utama** menjadi **fallback/cache** saja.
- Sumber data nyata (pilih):
  - **Google Places API (New)** — Text Search + Place Details + Place Photos
    (foto asli, rating, jam buka, alamat, koordinat, price level).
  - **OpenStreetMap (Nominatim + Overpass API)** — gratis, berbasis geografis,
    cocok untuk "wisata/kuliner dalam radius X km dari titik tujuan".
  - **Foursquare Places API** atau **Tripadvisor Content API** sebagai pelengkap.
- Query **berbasis koordinat + radius + kategori** (bukan pencocokan nama kota),
  sehingga Semarang/Medan/Makassar dst. mendapat data nyata, bukan nama karangan.
- Simpan ke SQLite dengan **koordinat, `cached_at` bertipe datetime yang benar, dan TTL**.
- Foto: ambil dari `photo_reference`/URL provider nyata — **hapus** `DESTINATION_PHOTO_MAP`
  fuzzy match.
- **Hapus** seluruh cabang template "Grand Hotel X"/"Pusat Kuliner Khas X". Bila tidak
  ada data → kembalikan status "tidak ada data" yang jujur.

### FASE 3 — Itinerary AI yang benar-benar dinamis
- Perbaiki **key mismatch RAG**: pastikan `build_rag_prompt` dan `validate_response`
  memakai key yang sama dengan yang dikirim (`attractions`, `culinary`, atau ubah
  pemanggil ke `venues`/`transport` — pilih satu kontrak).
- Kirim data **nyata** (hasil Fase 1 & 2) ke prompt, bukan `get_city_data()` statis.
- Gunakan **output JSON terstruktur** (`format: "json"` di Ollama) + validasi schema,
  bukan parsing teks bebas.
- **Injeksi variabel dinamis**: `destination`, `dateFrom`, `dateTo`, `budget`,
  `preferences`, cuaca, dan fakta provider.
- Bangun `days[]` **sesuai jumlah hari** dari rentang tanggal, bukan hardcoded 2 hari.
- Bila validasi AI gagal → tampilkan status jujur, jangan diam-diam tampilkan template
  lalu melabelinya "AI".

### FASE 4 — Ketahanan & observability
- Timeout proporsional (bukan 4s seragam), `circuit breaker` per-provider,
  retry + backoff, dan cache.
- Logging terstruktur: provider mana, latency, error asli (**jangan** `except:` kosong).
- Panel "Kesehatan Sumber Data" di UI (provider aktif/offline + timestamp data).

---

## 4. 📑 DOKUMENTASI CATATAN KERUSAKAN (Bug Audit Report)

Ringkasan poin yang **harus** dibereskan sebelum fase coding ulang:

| ID | Prioritas | Ringkas | Lokasi |
|---|---|---|---|
| A1/A2 | 🔴 Kritis | Aggregator hanya katalog hardcoded; tidak ada sumber live | `scraper/orchestrator.py`, `transport_scrapers.py` |
| A3 | 🔴 Kritis | Scraper Playwright mati / dead code, `initialize()` tak pernah dipanggil | `scraper/base_scraper.py`, `flight_scrapers.py`, `hotel_scrapers.py` |
| A4 | 🔴 Kritis | Fallback berisi data palsu USD | `flight_scrapers.py:76-86`, `hotel_scrapers.py:78-87` |
| A5 | 🟠 Tinggi | `cached_at` str dipanggil `.isoformat()` → error log berulang | `offline_cache/fetcher.py:108`, `database/dal.py:205-212` |
| A6 | 🔴 Kritis | `import ollama` bisa menggagalkan boot backend → 502 ke frontend | `ai/ollama_client.py:9-12`, `main.py:20` |
| B1 | 🔴 Kritis | Kota non-6 → nama generik karangan ("Grand Hotel X") | `offline_cache/indonesia_catalog.py:614-677` |
| B2 | 🔴 Kritis | Itinerary tak memakai scraper/cache, selalu statis | `main.py:613-643` |
| B3 | 🟠 Tinggi | Timeline selalu 2 hari | `main.py:706-809` |
| B4 | 🟠 Tinggi | Key mismatch RAG → AI tak melihat wisata/kuliner | `ai/rag_controller.py:11-13,31-34` vs `main.py:652-656` |
| B5 | 🟡 Sedang | "AI itinerary" sering hanya template statis | `main.py:670-703` |
| B6 | 🟡 Sedang | Foto via fuzzy match, sering tidak relevan | `main.py:113-216` |
| C1 | 🟠 Tinggi | Hydration error karena whitespace di `<html>` | `frontend/app/layout.tsx:1` |
| C2 | 🟡 Sedang | `attractions || venues` mencampur entitas | `frontend/app/results/page.tsx:131` |
| C3 | 🟡 Sedang | Dua endpoint/dua jalur pencarian tidak konsisten | `main.py`, route Next.js, `page.tsx` vs `search/page.tsx` |
| C4 | 🟢 Rendah | Hasil hilang saat refresh (sessionStorage) | `frontend/app/results/page.tsx:36-47` |
| C5 | 🟡 Sedang | Duplikasi logika harga statis di frontend | `lib/trainValidator.ts`, `data/kaiRoutes.ts` |

### Keputusan yang HARUS Anda ambil sebelum coding (blocker)
1. **Sumber tiket:** API resmi berbayar/berkuota (Amadeus/Duffel) — melanggar prinsip
   "gratis" tapi andal — **atau** scraping lokal yang rapuh & berisiko ToS/anti-bot?
2. **Sumber rekomendasi:** Google Places (butuh API key + billing) **atau**
   OSM/Nominatim/Overpass (gratis, kualitas bervariasi)?
3. **Peran Ollama:** tetap dipakai untuk narasi itinerary, dengan data nyata sebagai
   satu-satunya sumber fakta (RAG ketat)?

> **STATUS KEPUTUSAN — SUDAH DIJAWAB (17 Okt 2026):**
> 1. Sumber tiket → **Hybrid: API gratis lebih dulu (Travelpayouts/Aviasales, dst.),
>    scraping opsional** sebagai pelengkap.
> 2. Sumber rekomendasi → **Hybrid: OSM/Nominatim/Overpass untuk daftar tempat +
>    Google Places untuk foto & rating**.
> 3. Peran Ollama → **tetap narator itinerary, RAG ketat** (data nyata sebagai
>    satu-satunya sumber fakta).

---

# LAMPIRAN A — Hasil Penelusuran Runtime Fase 0 (17 Okt 2026)

Dokumen ini melengkapi audit statis di atas dengan temuan **saat runtime nyata**
(menjalankan backend, DB, dan test suite), serta status perbaikan Fase 0.

## A.1 Kondisi lingkungan SEBELUM perbaikan (akar "ERROR")

| Gejala | Bukti runtime | Diagnosis |
|---|---|---|
| Backend tidak bisa start → frontend selalu tampil "ERROR"/"Backend tidak terjangkau" | `.venv\Scripts\python.exe` → `error: uv trampoline failed to spawn Python child process ... entity not found (os error 2)` | Venv dibuat `uv` tetapi interpreter Python 3.12 yang dikelolanya (`...\uv\python\cpython-3.12-...`) **sudah hilang** |
| Venv kedua ikut rusak | `venv\Scripts\python.exe` menunjuk `/usr/bin/python.exe` | Venv itu dibuat di **Linux/WSL**, tidak valid di Windows |
| Tidak ada fallback interpreter | Python global = **3.15**, `python -c "import main"` → `ModuleNotFoundError: No module named 'fastapi'` | Tidak ada Python 3.12; semua dependency backend absen |
| Perintah README salah | `uvicorn src.main:app` (README.md, backend/README.md) | `backend/src/main.py` **tidak ada**; `main.py` berada di root `backend/` |

**Kesimpulan penting:** "ERROR" pada fitur tiket **bukan** bug logika endpoint,
melainkan **backend tidak pernah bisa dijalankan sama sekali**. Semua fitur lain
(rekomendasi, itinerary) juga terpengaruh.

## A.2 Perbaikan Fase 0 yang sudah diterapkan & diverifikasi

| ID | Perubahan | File | Verifikasi |
|---|---|---|---|
| F0-1 | Pasang `uv` 0.13.1, hapus `.venv` rusak, buat ulang venv **CPython 3.12.15**, pasang `requirements.txt`, pasang Chromium Playwright 121 | `.venv/` | `python --version` → 3.12.15; `import src.main` OK |
| F0-2 | Pindah `backend/main.py` → `backend/src/main.py`; Dockerfile `main:app` → `src.main:app`; 2 test `import_module("main")` → `"src.main"` | `src/main.py`, `Dockerfile:28`, `tests/test_tickets_search.py`, `tests/test_data_provenance.py` | `uvicorn src.main:app` **berhasil boot**; 26 test terkait lulus |
| F0-3 | `cached_at` yang bertipe `str` tidak lagi dipanggil `.isoformat()` | `src/offline_cache/fetcher.py` | `get_cached_venues("Yogyakarta")` → 9 item, `cached_at` = `2026-09-15 03:32:26`, **tanpa error** |
| F0-4 | Hapus text-node whitespace di `<html>` (hydration error) | `frontend/app/layout.tsx` | **Terverifikasi di browser** (Playwright+Chromium): versi bug → error `whitespace text nodes cannot be a child of <html>`; versi fix → **0 error**; HTML server `</head><body ...>` tanpa spasi |
| F0-5 | Hapus **13 baris venue karangan** (targeted) | `backend/data/travelos.db` | `venues` 40 → **27**; `sulawesi selatan` 3 → 0 |
| F0-6 | `import ollama` gagal → `ollama = None` (tidak menggagalkan boot); `check_availability` tak lagi `except:` kosong | `src/ai/ollama_client.py` | Backend boot walau `ollama-python`/server Ollama tidak ada |
| F0-7 | 6× `_mock_fallback` (USD palsu) → `return []` | `src/scraper/flight_scrapers.py` (3×), `hotel_scrapers.py` (3×) | 57 test lulus; tidak ada lagi harga USD karangan |

### Detail F0-5 (apa yang dihapus, apa yang dipertahankan)
Dihapus (nama template karangan):
`Museum X`, `Taman Kota X`, `Pasar Kuliner X`, `Gedung Bersejarah X`, `Tempat Ibadah X`
(untuk destinasi `jogja`, `Bali`), dan `Alun-Alun & Landmark Kota Sulawesi Selatan`,
`Wisata Alam & Panorama Sulawesi Selatan`, `Kuliner: Pusat Kuliner Khas Sulawesi Selatan`.

Dipertahankan (nama katalog asli): `Yogyakarta` (9), `Bandung` (8), `Malang` (5),
plus **5 baris duplikat** `malang` (huruf kecil) — duplikat casing, **bukan** karangan,
sengaja tidak dihapus sesuai scope. → **kandidat pembersihan lanjutan (Fase 2)**.

## A.3 Bukti boot & respons endpoint (server nyata)

```
GET  /api/health        → {"status":"healthy","database":"connected", ...}
GET  /api/tickets/search?origin=Jakarta&destination=Yogyakarta
     → 200, data katalog lokal, JUJUR: is_simulated=true, source_verified=false,
       data_source_note="...berasal dari katalog lokal (simulasi), bukan penyedia nyata"
POST /api/search (Jakarta→Yogyakarta)
     → success=True, fallback=True, is_simulated=True
       trains=5, flights=7, hotels=4, attractions=5, culinary=4
```

**Uji end-to-end lewat frontend (Next.js dev server, port 3000):**

| Skenario | Hasil | Kesimpulan |
|---|---|---|
| Semua route (`/`, `/search`, `/results`, `/itinerary`, `/monitor`, `/settings`) | HTTP **200**, **0 hydration error**, 0 page error | Frontend sehat (bukti F0-4) |
| `POST /api/search` (home) + **backend HIDUP** | 200, `success=true, fallback=true, is_simulated=true`, venues `cached_at` = string | Proxy + F0-3 OK |
| `POST /api/tickets/search` (`/search`) + **backend HIDUP** | 200, `fallback=false, is_simulated=true`, trains=5 flights=7 hotels=4 | Proxy OK |
| `POST /api/tickets/search` (`/search`) + **backend MATI** | 200, fallback `nextjs_local_engine` (jujur), **tetapi hotels/attractions/culinary/venues = KOSONG** | Rekomendasi hilang saat backend mati |
| `POST /api/search` (home) + **backend MATI** | **HTTP 502** `{"success":false,"error":"Backend tidak terjangkau..."}` | **Inilah "ERROR" yang Anda lihat** |


## A.4 Hasil test suite

```
pytest -q -p no:asyncio   →  57 passed, 8 skipped, 5 errors
pytest tests/test_tickets_search.py tests/test_data_provenance.py → 26 passed
```

## A.5 TEMUAN BARU saat runtime (belum diperbaiki — di luar scope F0)

| ID | Prioritas | Temuan | Bukti | Usulan |
|---|---|---|---|---|
| R1 | 🟠 Tinggi | **Test async tidak bisa jalan**: `pytest-asyncio==0.23.3` tidak kompatibel dengan `pytest==8.0.0` → `INTERNALERROR: 'Package' object has no attribute 'obj'` | Error saat koleksi bila plugin aktif | Naikkan pin ke `pytest-asyncio>=0.23.4` (mis. `0.24.x`) di `requirements.txt` |
| R2 | 🟡 Sedang | **5 test DB error di Windows**: fixture `temp_db` menghapus file SQLite padahal `DatabaseConnection` belum ditutup → `PermissionError: [WinError ...]` | `tests/test_database_simple.py:11-17` | Tambah `db.close()` di teardown fixture |
| R3 | 🟢 Rendah | **`__pycache__` basi dari lokasi lama** (`D:\Travel OS`) → warning/lokasi kode menunjuk path lama | 142 folder `__pycache__` (di luar `.venv`) | Sudah dibersihkan; path kini konsisten `C:\...` |
| R4 | 🟡 Sedang | **`/api/tickets/search` mengembalikan `success:false`** meski HTTP 200 (data simulasi) → berisiko ditafsirkan "ERROR" oleh frontend | respons `GET /api/tickets/search` | Selaraskan kontrak: gunakan `success:true` + `fallback:true` (seperti `POST /api/search`), atau perbaiki penafsiran frontend |
| R5 | 🟢 Rendah | **Ollama tidak terpasang** di mesin ini → fitur AI itinerary akan memakai jalur non-AI sampai Ollama diinstal | `ollama` tidak ada di PATH | Instal Ollama + `ollama pull qwen2.5:1.5b` bila ingin AI aktif |
| R6 | 🔴 Kritis | **Dua jalur pencarian tidak konsisten**: home (`/api/search`) → **502 "Backend tidak terjangkau"** bila backend mati; `/search` (`/api/tickets/search`) → 200 fallback lokal **tetapi tanpa hotel/wisata/kuliner** | `app/api/search/route.ts` vs `app/api/tickets/search/route.ts`; diuji dengan backend hidup & mati | Satukan jalur; fallback lokal harus mencakup rekomendasi (ini bagian dari Fase 1–2) |
| R7 | 🟢 Rendah | Turbopack pernah panic `Next.js package not found` pada `/search/page` — **hanya saat saya mengedit file sambil dev server hidup**; start bersih = 0 panic | log panic `next-panic-*.log`; start bersih: 0 FATAL | Tidak ada aksi; jangan edit `layout.tsx` saat HMR berjalan |

## A.6 Yang BELUM terselesaikan (jujur) — inti keluhan Anda masih ada

Fase 0 hanya **memulihkan stabilitas & kejujuran data**. Dua keluhan utama **belum**
diperbaiki dan menjadi isi Fase 1–3:

- **"Aggregator tiket selalu ERROR / data ngawur":**
  Backend kini hidup dan menjawab, **tetapi** hasil masih **100% katalog lokal
  (simulasi)** — tidak ada sumber live. `orchestrator.py` masih memaksa
  `external_source_verified=False`. → **Fase 1** (Hybrid API gratis + scraping opsional).
- **"Rekomendasi ngawur / statis":**
  Data karangan sudah dibersihkan, **tetapi** sumbernya (`indonesia_catalog.py`)
  masih katalog statis 6 kota. → **Fase 2** (OSM + Google Places, berbasis
  koordinat/radius).
- **Itinerary AI:** masih statis/template (RAG key mismatch belum diperbaiki). → **Fase 3**.

**Jadi: jangan anggap aplikasi "sudah beres".** Fase 0 = fondasi; nilai nyata baru
muncul setelah Fase 1–3.

---

# LAMPIRAN B — Implementasi Fase 1 & Fase 2 (17 Okt 2026)

## B.1 Ringkasan status

| Fase | Status | Bukti |
|---|---|---|
| **Fase 1** — Aggregator tiket (provider nyata) | ✅ **Kode selesai & teruji**; harga live butuh token gratis Anda | `src/providers/*`, `orchestrator.py`, `POST /api/search`, `GET /api/providers/health` |
| **Fase 2** — Rekomendasi dinamis (OSM) | ✅ **Aktif & terbukti menarik data nyata** (180 wisata + 196 kuliner Bandung/Yogyakarta dari OSM) | `src/places/*`, tabel `places` + `geo_cache` |
| **Fase 2** — Enrichment Google (foto/rating) | 🟡 **Kode siap, tidak aktif** sampai `GOOGLE_PLACES_API_KEY` diisi | `src/places/google_places.py` |
| **Scraping Playwright** | ⛔ Tidak diaktifkan (`ENABLE_SCRAPING=false`) — opsi terakhir, belum diimplementasi | `src/scraper/*_scrapers.py` (fallback kosong) |
| **Fase 3** — Itinerary AI dinamis | ⛔ Belum (sesuai rencana) | — |

## B.2 Fase 1 — Provider tiket (bukan fabrikasi)

- **Provider aktif**: `travelpayouts_flights` (Aviasales `/aviasales/v3/prices_for_dates`, fallback `/v1/prices/cheap`),
  `travelpayouts_hotels` (`engine.hotellook.com/api/v2/cache.json`), `deep_link_train` (hanya tautan resmi, tanpa harga).
- **Konfigurasi terpusat** di `src/config.py` (`TRAVELPAYOUTS_TOKEN`, `TRAVELPAYOUTS_MARKER`, `TARGET_CURRENCY=IDR`,
  `PROVIDER_TIMEOUT_SECONDS`). Contoh lengkap: `backend/.env.example`.
- **Kode IATA**: `src/providers/iata.py` — kota Indonesia yang dikenal dipetakan; kota tak dikenal → `ProviderError`
  (tidak menebak). Konversi mata uang: `src/providers/fx.py`.
- **Timeout & paralel**: tiap provider dibungkus `asyncio.wait_for` dan dijalankan paralel
  (`asyncio.gather(return_exceptions=True)`); kegagalan satu provider tidak menjatuhkan yang lain.
- **Tanpa provider aktif** (token belum diisi): respons **KOSONG** + `booking_links` resmi + catatan jujur.
  **Tidak ada harga katalog lokal yang ditampilkan sebagai harga tiket.**

## B.3 Fase 2 — Tempat wisata & kuliner dari OpenStreetMap

Alur: `normalize_destination` → cache `geo_cache` (Nominatim, 1 req/detik, TTL 180 hari) → Overpass per kategori
(radius 15 km, TTL 30 hari) → `upsert` ke tabel `places` → enrichment Google (opsional, TTL 7 hari).

- **Overpass publik lambat** (terukur **26–45 detik** per query; tidak bergantung radius). Karena itu respons
  pencarian **tidak menunggu** Overpass:
  - cache segar → langsung dipakai;
  - cache kedaluwarsa → **cache lama disajikan + refresh berjalan di latar belakang** (`places.loading=true`);
  - belum ada cache → hasil kosong + `loading=true` + catatan jujur, refresh latar belakang berjalan.
- **Ketahanan**: 3 endpoint Overpass dicoba berurutan (`OVERPASS_MIRRORS`) dalam 2 putaran (`OVERPASS_ATTEMPTS`)
  dengan jeda; server publik memang sering balas HTTP 429/500/502 saat sibuk.
- **Cache per kategori**: satu kategori gagal (mis. `attraction`) **tidak** dianggap "segar" → akan dicoba lagi
  pada pencarian berikutnya (tidak terkunci 30 hari).
- **Kejujuran data**: elemen OSM tanpa nama/koordinat dilewati; OSM **tidak punya rating** (hanya Google);
  `entrance_fee` yang tidak diketahui ditulis **"Belum diketahui"** (bukan "Gratis"); `location` kosong bila OSM
  tidak menyediakan alamat.
- **Batas tampilan**: `MAX_PLACES_PER_CATEGORY=40` dikirim ke UI (DB tetap menyimpan semua), diurutkan berdasarkan
  kelengkapan data (foto/rating/jam/alamat) — **bukan klaim popularitas**.

## B.4 Semantik provenance (tidak ada lagi "live" palsu)

| Label | Arti | Dipakai di |
|---|---|---|
| `data_source="no_live_provider"`, `source_verified=false`, `is_simulated=false` | Tidak ada provider live; **bukan** simulasi, tanpa data karangan | Respons tiket tanpa token |
| `data_source="backend_unreachable"` | Backend Travel OS mati | Route handler Next.js |
| `confidence="indicative"` | Harga dari cache partner (Travelpayouts) — **bukan tarif real-time** | `Offer` provider |
| `data_source="osm_overpass"`, `source_verified=true` | Data nyata OpenStreetMap | `places`, `attractions`, `culinary` |
| `is_simulated=true` | Katalog lokal (hanya jalur eksplisit/uji) | `generate_fallback_tickets`, itinerary lama |

`/api/search` memisahkan **provenance tiket** (top-level `data_source`/`source_verified`) dari
**provenance tempat** (`places.*`) — tempat OSM yang nyata **tidak** membuat tiket terlihat "live".

Di UI (`PriceCard.tsx`) badge sumber data kini 4 keadaan: **SIMULASI**, **HARGA INDIKATIF**, **DARI PROVIDER**,
**BELUM TERVERIFIKASI**. Halaman hasil juga memisahkan banner **"Tidak ada provider tiket live"** dari
**"Data SIMULASI"**, serta menampilkan **tautan pencarian resmi** dan tombol **"Muat ulang data tempat"**.

## B.5 Bukti runtime (server nyata, 17 Okt 2026)

```
GET  /api/providers/health
     → travelpayouts_flights configured=false, travelpayouts_hotels configured=false,
       deep_link_train configured=true (0 harga, hanya tautan)
POST /api/search (Jakarta→Bandung, cache dingin)
     → 1.75 detik; data_source=no_live_provider; source_verified=false; is_simulated=false;
       trains=0 flights=0 hotels=0; places.loading=true; booking_links=3
POST /api/search (Jakarta→Bandung, setelah refresh latar belakang)
     → 0.19 detik; attractions=40 (dibatasi), culinary=40; places.source_verified=true;
       places.loading=false; note="Data tempat dari cache lokal (sumber: OpenStreetMap)."
POST /api/search (Jakarta→Yogyakarta, probe langsung OSM)
     → attractions=180, culinary=190 (data nyata OSM), cache panggilan kedua tanpa jaringan
```

**Perbaikan performa nyata:** respons pencarian dingin turun dari **~70 detik → 1,75 detik**.

## B.6 Status R1–R7 (temuan Fase 0)

| ID | Status | Catatan |
|---|---|---|
| R1 | ✅ **Selesai** | `pytest-asyncio` dinaikkan ke `0.23.8`; suite kini dijalankan **tanpa** `-p no:asyncio`. |
| R2 | ✅ **Selesai** | Fixture `dal` di `test_database_simple.py` menutup koneksi → `PermissionError` hilang. |
| R3 | ✅ Selesai (Fase 0) | `__pycache__` basi dibersihkan. |
| R4 | ✅ **Selesai** | `GET /api/tickets/search` kini `success=true` + `fallback=true` (kontrak selaras). |
| R5 | 🟡 Terbuka | Ollama tidak terpasang → itinerary memakai jalur non-AI (di luar scope). |
| R6 | ✅ **Selesai** | Dua jalur disatukan: `/search` satu request ke `/api/tickets/search`; fallback lokal dihapus. |
| R7 | 🟢 Info | Jangan edit `layout.tsx` saat dev server hidup. |

## B.7 Hasil test suite (setelah Fase 1–2)

```
backend : pytest -q          → 96 passed, 0 skipped, 0 errors
frontend: npm test           → 30 passed
frontend: npx tsc --noEmit   → exit 0 (tanpa error tipe)
```

Tes baru: `test_providers.py`, `test_places_osm.py`, `test_scraper.py` (ditulis ulang), `test_tickets_search.py`
(diperluas: pemisahan provenance tiket vs tempat), `test_data_provenance.py`, `frontend/tests/data-provenance.test.mjs`
(diperluas: anti-fabrikasi di route handler & `trainValidator`).

## B.8 Batasan jujur yang MASIH ada

1. **Harga tiket live belum tampil** sampai Anda mengisi `TRAVELPAYOUTS_TOKEN` (gratis). Tanpa itu, aplikasi
   menampilkan **tautan resmi** — bukan harga karangan. Harga Travelpayouts sendiri **indikatif** (cache partner),
   bukan tarif real-time; label UI menyatakannya.
2. **Tidak ada API kereta Indonesia publik** (KAI tidak menyediakan API publik) → moda kereta hanya berupa tautan
   resmi, bukan harga.
3. **Google Places belum aktif** (butuh API key + billing). Tanpa itu, tempat OSM **tanpa foto & tanpa rating**.
4. **Overpass publik bisa lambat/gagal** (26–45 detik, kadang 429/500). Mitigasi: cache TTL, mirror, retry,
   refresh latar belakang — tetapi pencarian **pertama** untuk destinasi baru akan menampilkan tempat kosong
   sementara (dengan tombol muat ulang), bukan data karangan.
5. **Watchlist/monitor harga** hanya memantau snapshot pencarian Anda sendiri (bukan polling OTA langsung);
   teks UI sudah disesuaikan agar tidak menyesatkan.
6. ~~**Fase 3 (itinerary AI dinamis)** belum dikerjakan.~~ -> **Selesai** (lihat LAMPIRAN C).

---

# LAMPIRAN C — FASE 3: Itinerary dinamis (Ollama + RAG ketat atas data OSM)

## C.1 Prinsip

**Ollama = narator, bukan sumber fakta.** Semua fakta (nama tempat, alamat, jam buka, HTM,
koordinat, foto) berasal dari data **OpenStreetMap** (Fase 2). Model bahasa hanya memilih &
mengurutkan tempat dan menulis prosa; keluarannya **divalidasi ketat** sehingga tidak boleh
menyebut tempat atau harga di luar whitelist.

## C.2 Yang dihapus (fabrikasi)

| Item | Alasan |
|---|---|
| `/api/itinerary/generate` lama (hardcoded `days`) | Rating 4.8/4.9, harga "Rp 30.000 - Rp 50.000", jam "24 jam" — semua karangan |
| `DESTINATION_PHOTO_MAP` + `get_photo_for_item()` | Foto stok Unsplash yang dipasangkan lewat kecocokan string, bukan foto tempat nyata |
| `annotate_simulated()` | Tidak lagi dipakai (tidak ada jalur simulasi) |
| `src/offline_cache/indonesia_catalog.py` | 6 katalog kurasi dengan harga/rating/HTM/`booking_url` karangan |
| `frontend/app/components/VisualItineraryDisplay.tsx` | Dead code (tak diimpor), berisi fallback foto stok + perbandingan harga karangan |

## C.3 Kontrak baru `/api/itinerary/generate`

Field provenance baru (semua jujur):

| Field | Arti |
|---|---|
| `places_source` | `"osm_overpass"` — sumber tempat nyata |
| `places_source_verified` | `true` bila ada tempat dari OSM |
| `itinerary_source` | `"ollama"` (AI tervalidasi) / `"template"` (non-AI dari OSM) / `"none"` (tanpa data) |
| `ai_model` | Nama model yang benar-benar dipakai, atau `null` |
| `is_simulated` | **Selalu `false`** — tidak ada data karangan |
| `source_verified` | `true` hanya bila ada hari **dan** tempat dari OSM |
| `hotels_source_verified` | `true` hanya bila provider hotel live mengembalikan penawaran nyata |
| `note`, `ai_reason` | Alasan degradasi bila Ollama tidak tersedia/gagal |

Mekanisme anti-halusinasi:

1. **Whitelist** `TEMPAT_DIIZINKAN` (nama persis dari OSM) disuntik ke prompt di blok ber-delimiter
   (`<<<DATA_OSM>>>`).
2. **Output JSON terstruktur** (`format: "json"`), bukan markdown bebas.
3. `validate_itinerary()` menolak keluaran yang menyebut nama **di luar** whitelist (retry 2x, lalu
   jatuh ke template).
4. `strip_invented_prices()` menghapus pola harga dari prosa model.
5. Fakta aktivitas (nama/HTM/foto/koordinat/jam) **ditempel backend dari DB**, bukan dari model.
6. `_merge_ai_days()` membuang aktivitas yang namanya tetap tidak cocok (lapisan kedua).

## C.4 Degradasi anggun

| Kondisi | Perilaku |
|---|---|
| Ollama tidak terpasang / `ENABLE_OLLAMA=false` / server mati | `itinerary_source="template"`, itinerary tetap tersusun dari data OSM nyata (bukan error) |
| Ollama menjawab tapi berhalusinasi | Ditolak validator -> retry -> template |
| Ollama mengembalikan JSON rusak | Sama seperti di atas (`extract_json` gagal -> template) |
| Tidak ada data OSM sama sekali | `days=[]`, `itinerary=""`, `itinerary_source="none"` + catatan jujur; UI menampilkan pesan, bukan itinerary karangan |
| Data OSM sedang diambil (cache kosong) | `places_loading=true` + catatan "coba lagi"; UI menampilkan tombol/muat ulang |

## C.5 Konfigurasi baru (`backend/.env`)

```
ENABLE_OLLAMA=true
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_TIMEOUT_SECONDS=120
ITINERARY_MAX_DAYS=5
ITINERARY_MAX_PLACES=25
```

## C.6 Perubahan frontend (`itinerary/page.tsx`)

- `<img>` **hanya** dirender bila `image_url` ada; jika tidak -> placeholder ikon (bukan foto karangan).
- Fallback karangan dihapus: `rating || '4.8'`, `entrance_fee || 'Gratis'`, `price_range || 'Terjangkau'`,
  `days?.length || 2`.
- Label "SIMULASI — katalog lokal" & "estimasi simulasi" **dihapus**; diganti banner provenance:
  sumber narasi (Ollama/template/tidak ada) + "Data tempat: OpenStreetMap · terverifikasi/belum terverifikasi".
- Klaim "Foto Nyata Beresolusi Tinggi" diganti "Foto bila tersedia dari sumber" + catatan bila OSM tidak punya foto.
- Kartu penginapan hanya muncul bila provider hotel live mengembalikan data; label "Harga indikatif dari provider".
- State kosong ditangani dengan pesan jujur.

## C.7 Hasil test suite (setelah Fase 3)

```
backend : pytest -q          -> 112 passed, 0 skipped, 0 errors
frontend: npm test           -> 31 passed
frontend: npx tsc --noEmit   -> exit 0
```

Tes baru: `backend/tests/test_ai.py` (ditulis ulang: prompt terisolasi, validator menolak nama
karangan, scrub harga, degradasi tanpa raise), `backend/tests/test_itinerary_generate.py` (endpoint:
sumber OSM, fallback template, tanpa tempat -> kosong jujur, hotel hanya dari provider),
`frontend/tests/data-provenance.test.mjs` (anti-fabrikasi di halaman itinerary + verifikasi
`VisualItineraryDisplay` sudah dihapus).

## C.8 Batasan jujur Fase 3

1. **Ollama belum terpasang di mesin ini** -> jalur aktif saat ini adalah `itinerary_source="template"`
   (deterministik dari OSM). Jalur `"ollama"` teruji lewat unit test dengan klien tiruan; verifikasi
   end-to-end dengan model nyata menunggu Ollama + `OLLAMA_MODEL` tersedia.
2. **Template non-AI bersifat generik** (judul hari & deskripsi fallback berpola); kekayaan narasi
   sepenuhnya bergantung pada ketersediaan Ollama.
3. **Foto & rating tempat** tetap kosong sampai `GOOGLE_PLACES_API_KEY` diisi (OSM tidak menyediakan foto/rating).
4. **Penginapan** hanya muncul bila `TRAVELPAYOUTS_TOKEN` diisi; tanpa itu kartu hotel disembunyikan.

---

# LAMPIRAN D — Fase 3 lanjutan: penjadwalan sadar jam buka + integrasi provider aman (17 Okt 2026)

## D.1 Prinsip

1. **Jangan menjadwalkan tempat yang belum buka.** Jam buka OSM diparse; bila jelas
   tutup pada sebuah slot, tempat TIDAK ditaruh di slot itu.
2. **Jangan menebak.** Bila `opening_hours` tak bisa diparse dengan yakin, hasilnya
   `None` = *jam buka tidak diketahui*; tempat tetap dijadwalkan (asumsi waktu standar)
   tetapi ditandai `hours_known=false` dan UI menulis "Jam buka belum diketahui".
3. **Jangan menyamakan dua sebab berbeda.** Tempat yang tak dapat slot karena
   **kapasitas** (4 slot/hari) dipisahkan dari yang **tutup** (`jam_buka`). Hanya yang
   benar-benar tertutup jam buka yang dilaporkan ke pengguna.
4. **Jangan membocorkan kredensial.** URL foto Google memuat API key; foto disajikan
   lewat backend, bukan dirender langsung di browser.

## D.2 Opsi A — Penjadwalan sadar jam buka

**Berkas baru:**

| Berkas | Tugas |
|---|---|
| `backend/src/itinerary/hours.py` | Parser `opening_hours` OSM (subset konservatif, tanpa dependensi) + `is_open_during` / `is_open_at` |
| `backend/src/itinerary/scheduler.py` | Penugasan slot (Pagi/Siang/Sore/Malam) yang menghormati jam buka |

**Sintaks yang ditangani** (terverifikasi pada data nyata): `24/7`, `Mo-Fr 07:30-16:00`,
`Tu-Fr 15:00-21:00; Sa-Su 12:00-21:00`, `Mo-Th, Sa 09:00-12:00, 14:00-16:30`,
`Tu-Su 11:00-23:00; Mo off`, `21:00-03:00` (lewat tengah malam), `Mo-Su,PH 10:00-22:00`,
`Su-Fr 07:00-23:00; Sa 07:00-00:00`, `06:00-10:00`.

**Cakupan pada DB nyata (`backend/data/travelos.db`):**

```
46 nilai opening_hours unik -> 44 diparse, 2 mengembalikan None
  None: "Mon-Sat: 10 AM - 10 PM, Sun & Holiday: 08 AM - 10 PM"  (non-standar)
        "Su 08:30"                                              (malformed)
```

Kedua nilai yang gagal memang tidak dapat diinterpretasi dengan yakin → `None`
(tidak menebak), bukan "tutup".

**Semantik OSM yang diikuti:** hari yang tidak disebut = tutup
(`Mo-Fr ...` ⇒ Sabtu/Minggu tutup); `off` = tutup; `PH` diabaikan (tidak ada
kalender hari libur Indonesia di sistem).

**Bukti end-to-end (Yogyakarta, 2026-11-02 s/d 04, server nyata):**

```
itinerary_source=template  source_verified=True  is_simulated=False
scheduling: scheduled=12 unplaced=68 closed=1 capacity=67
H1 Malam Hari (19:00-21:00) | Bakmi Jawa Sunar | jam=17:00-24:00   <-- sebelumnya salah: 12:00-14:00
```

Sebelum perbaikan, `Bakmi Jawa Sunar` (`17:00-24:00`) dijadwalkan **Siang**.
Sesudah: **Malam**. `closed=1` adalah satu-satunya tempat yang memang tutup pada
seluruh slot (sebuah tempat `21:00-03:00`, sedangkan slot terakhir saat itu 19:00-21:00);
67 sisanya adalah *kapasitas*, bukan "tutup".

> `closed=1` di atas **sudah diselesaikan** di LAMPIRAN E (slot larut malam
> `21:00-03:00`); angkanya kini `closed=0`.

## D.3 Opsi B — Provider eksternal & foto aman

**Terverifikasi (bukan diasumsikan):**

- `TRAVELPAYOUTS_TOKEN` → `ProviderConfig.travelpayouts_token` (`.travelpayouts_enabled`).
- `GOOGLE_PLACES_API_KEY` → `PlacesConfig.google_places_api_key` (`.google_enabled`).
- `load_env_file()` memuat `backend/.env` ke environment (diuji dengan berkas sementara).
- Dengan kunci terisi: `providers_health()` menandai ketiga provider `configured=true`;
  `places.google_places_enabled=true`. Dengan kosong: `configured=false`, dan
  `GooglePlacesClient.search_place` **tidak memanggil jaringan**.
- Dengan kunci terisi tetapi gagal (mis. 403): `search_place` mengembalikan `{}`
  (tanpa karangan) dan `status()` melaporkan error jujur.

**Perbaikan nyata:**

| # | Masalah | Perbaikan |
|---|---|---|
| B-1 | URL foto Google memuat API key dan dirender `<img>` → **key bocor ke browser** | Endpoint baru `GET /api/places/photo?key=<place_key>`; `place_to_ui` mengalihkan foto Google ke URL backend. Key tetap di server. Endpoint menolak host non-Google (anti-SSRF). |
| B-2 | Enrichment Google hanya jalan di jalur *fetch* Overpass; jalur *cache-hit* langsung `return` → membubuhkan key **tidak** memunculkan foto sampai TTL 30 hari | `_enrich_if_due()` memperkaya cache lama saat kunci Google aktif, dibatasi kuota + cooldown TTL 7 hari (marker disimpan di `geo_cache`, tanpa perubahan skema) |
| B-3 | Kandidat enrichment mengikuti urutan mentah | Kandidat dipilih dari hasil `_rank` (tempat paling lengkap lebih dulu) |
| B-4 | Frontend TIDAK punya proxy `/api/*` generik (hanya handler eksplisit) → `image_url` relatif akan 404 di server Next | Route baru `frontend/app/api/places/photo/route.ts` meneruskan byte gambar dari backend (tanpa parse JSON, tanpa menyentuh kunci) |

> Catatan: B-4 ditemukan lewat verifikasi end-to-end (bukan unit test) — `GET :3000/api/places/photo` awalnya 404. Setelah route ditambahkan: `?key=<tak dikenal>` → 404 jujur, tanpa `key` → 400, dan byte gambar diteruskan apa adanya.

## D.4 Kontrak API tambahan (`/api/itinerary/generate`)

Aditif (tidak memecah UI lama):

```jsonc
{
  "unscheduled_places": [ { "name": "...", "category": "Kuliner", "opening_hours": "...", "reason": "jam_buka" } ],
  "days": [ { "activities": [ { "opening_hours": "17:00-24:00",
                                "open_at_scheduled_time": true,   // true | null
                                "hours_known": true } ] } ],
  "metadata": { "scheduling": { "scheduled": 15, "unplaced": 65,
                                "unplaced_closed": 0, "unplaced_capacity": 65,
                                "unplaced_places": [ ... ], "hours_aware": true } }
}
```

`period` pada aktivitas bisa bernilai `"Pagi Hari"`, `"Siang Hari"`, `"Sore Hari"`,
`"Malam Hari"`, atau `"Malam Hari (larut)"` (slot `21:00-03:00`, lihat LAMPIRAN E).

`open_at_scheduled_time` bernilai `true` (jam buka diketahui & terbuka pada slot) atau
`null` (jam buka tidak diketahui). Nilai `false` tidak pernah muncul karena tempat yang
jelas tutup tidak dijadwalkan — inilah wujud nyata aturan "jangan menjadwalkan yang belum buka".

## D.5 Konfigurasi

Tidak ada kunci baru. `MAX_GOOGLE_CALLS_PER_SEARCH` tetap **5** (sesuai keputusan Anda).
`backend/.env.example` kini memuat langkah aktivasi + verifikasi (`GET /api/providers/health`).

## D.6 Hasil test suite (setelah Fase 3 lanjutan)

```
backend : pytest -q          -> 171 passed, 0 skipped, 0 errors
frontend: npm test           -> 34 passed
frontend: npx tsc --noEmit   -> exit 0
```

Tes baru: `backend/tests/test_opening_hours.py` (parser: 21 kasus nyata + 8 kasus "harus None"),
`backend/tests/test_scheduler.py` (warung malam tidak dijadwalkan siang, jam tidak diketahui
tetap dijadwalkan, kapasitas vs tutup, lintas hari), `backend/tests/test_provider_activation.py`
(gating kunci, `.env` → config, Google gagal = `{}`, foto Google dialihkan ke proxy tanpa bocor key,
DAL `get_place_by_key`, endpoint foto 404/400/502/200). Frontend: 3 tes anti-fabrikasi baru
(jam buka jujur di UI, tidak ada URL Google ber-API-key di seluruh `app/`, dan proxy foto
meneruskan byte gambar tanpa menyentuh kunci rahasia).

## D.7 Batasan jujur Fase 3 lanjutan

1. ~~**Slot terakhir 19:00-21:00** ⇒ tempat yang baru buka pukul 21:00 (mis. `21:00-03:00`)
   tidak dapat slot dan dilaporkan sebagai `jam_buka`.~~ **Diselesaikan di LAMPIRAN E**
   dengan menambahkan slot larut malam `21:00-03:00`.
2. **Hanya ~7,7% tempat (55/712) punya `opening_hours`** di OSM. Sisanya memakai asumsi
   waktu standar dan ditandai `hours_known=false` (bukan jam buka karangan).
3. **Proxy foto** memerlukan `GOOGLE_PLACES_API_KEY` di sisi server; tanpa itu tidak ada
   foto (perilaku jujur). Foto OSM (tag `image`) tetap diteruskan apa adanya.
4. **Aktivasi provider** masih menunggu kunci nyata dari Anda (Travelpayouts token / Google
   Places key). Yang sudah terverifikasi: pembacaan `.env`, gating, perilaku gagal, dan alur foto aman.

---

# LAMPIRAN E — Slot larut malam (21:00-03:00) pada scheduler (17 Okt 2026)

## E.1 Masalah

Slot terakhir tadinya `19:00-21:00`, sehingga tempat yang baru buka pukul 21:00
(mis. `Gudeg Mbak Sasha (Lesehan)` = `21:00-03:00`) tidak punya slot dan dilaporkan
sebagai `unplaced_closed` — padahal ia **tidak** tutup, hanya buka lebih malam.

## E.2 Perubahan

| Berkas | Perubahan |
|---|---|
| `backend/src/itinerary/hours.py` | `_blocks()` menerima `window_end`; jendela yang melewati tengah malam juga menilai interval **hari berikutnya** (digeser `+1440`) |
| `backend/src/itinerary/scheduler.py` | Slot ke-5 `("21:00 - 03:00", "Malam Hari (larut)", …, 27*60)`; `capacity` = jumlah slot |

Dua aturan jujur yang menyertai slot baru:

1. **Tidak menebak.** Slot larut hanya diisi bila jam buka **pasti terbuka**, atau jam
   buka tidak diketahui **dan** tempatnya kuliner. Museum tanpa jam buka tidak ditaruh
   pada pukul 21:00 hanya karena "tidak ada datanya".
2. **Tidak merebut slot.** Slot larut diutamakan untuk tempat yang **hanya** bisa di
   slot larut (`21:00-03:00`), agar ia tidak kalah dari tempat yang bisa dijadwalkan
   lebih awal (`10:00-23:00`).

Tidak ada perubahan skema API: `period` baru (`"Malam Hari (larut)"`) mengalir apa adanya
ke UI karena bersifat data-driven.

## E.3 Bukti end-to-end (Yogyakarta, 2026-11-02 s/d 04, server nyata)

```
itinerary_source=template  source_verified=True  is_simulated=False
scheduled=15  closed=0  capacity=65          <-- sebelumnya closed=1
H1 21:00 - 03:00 | Gudeg Mbak Sasha (Lesehan) | jam=21:00-03:00
H2 21:00 - 03:00 | Mediterranea by Kamil      | jam=Tu-Su 11:00-23:00; Mo off
H3 21:00 - 03:00 | Alembana                   | jam=Mo-Su 10:00-23:00
```

`unplaced_closed` turun dari **1 → 0**: tidak ada lagi tempat yang keliru dilaporkan
"tutup". Penjadwalan lain (Bakmi Jawa Sunar di `Malam Hari`) tetap seperti semula
karena slot 1-4 diisi lebih dulu — tidak ada regresi.

## E.4 Hasil test suite (setelah slot larut malam)

```
backend : pytest -q          -> 179 passed, 0 skipped, 0 errors
frontend: npm test           -> 34 passed
frontend: npx tsc --noEmit   -> exit 0
```

Tes baru: jendela lintas tengah malam (`21:00-27:00` menangkap `01:00-05:00`, tetapi
jendela siang **tidak** menilai hari berikutnya), tempat larut malam dapat slot
(bukan `closed`), museum tanpa jam buka tidak masuk slot larut, dan tempat `21:00-03:00`
menang slot larut atas tempat yang bisa dijadwalkan siang.

## E.5 Batasan jujur yang tersisa

1. Slot larut = `21:00-03:00`. Tempat yang baru buka pukul **04:00** (mis. `04:00-08:00`)
   tetap tidak dapat slot dan dilaporkan `jam_buka` — itu benar, bukan kekeliruan.
2. Jam buka tetap hanya tersedia untuk ~7,7% tempat di OSM; sisanya memakai asumsi
   waktu standar dengan `hours_known=false`.
3. Aktivasi provider nyata (foto & kartu hotel) masih menunggu kunci dari Anda.


# LAMPIRAN F - Aktivasi harga live + kejujuran tanggal & penutupan API hotel (17 Okt 2026)

## F.1 Konteks

Setelah `TRAVELPAYOUTS_TOKEN` diisi di `backend/.env` dan backend di-restart,
health provider menunjukkan `configured=true` untuk penerbangan **dan** hotel.
Namun uji **nyata** (bukan sekadar health) menemukan dua masalah yang harus
diselesaikan secara jujur:

1. **Tanggal penerbangan tidak ditampilkan.** Pencarian 2-4 Nov mengembalikan
   penawaran bertanggal **26 Nov** (tarif termurah sebulan) karena endpoint
   `prices_for_dates?departure_at=2026-11-02` mengembalikan `data: []` dan
   sistem jatuh ke `prices/cheap?depart_date=2026-11`. Kartu harga hanya
   menampilkan **jam**, bukan tanggal, sehingga harga terlihat seolah untuk
   tanggal yang dicari.
2. **Harga hotel tidak mungkin diaktifkan.** Endpoint Hotellook
   (`engine.hotellook.com/api/v2/cache.json`) membalas **HTTP 404**.

## F.2 Bukti penutupan Hotellook (bukan salah token/konfigurasi)

- `engine.hotellook.com/api/v2/cache.json` -> **404**, baik **tanpa** maupun
  **dengan** token asli (token dibaca dari `.env` saat runtime, nilainya tidak
  pernah ditampilkan).
- Endpoint yang diklaim ada pada artikel pihak ketiga
  (`api.travelpayouts.com/v1/hotels/search`) -> **404** (tidak ada).
- FAQ resmi Travelpayouts *"FAQ on the closure of Hotellook"*:
  > "The Hotellook API **was fully disabled**. From that date, any requests
  > stopped returning data and instead return an error."
  > "What alternative APIs can I use to replace Hotellook functionality?
  > **Unfortunately, at this moment no other hotel brand offers API** to
  > Travelpayouts partners."

Kesimpulan: Hotellook ditutup permanen **20 Oktober 2025**; tidak ada API
harga hotel pengganti. Kode provider lama juga **tidak pernah mengirim token**.
Karena itu harga hotel **tidak boleh** dikarang, dan hanya tautan resmi yang
ditampilkan.

## F.3 Perubahan (P1 + P2)

**P1 - Kejujuran tanggal penerbangan**

- `backend/src/providers/travelpayouts_flights.py`: `_fetch` kini mengembalikan
  `(payload, basis)`; setiap penawaran diberi `price_basis`:
  `requested_date` (tanggal ada di rentang yang diminta), `nearby_date` (dari
  endpoint per-tanggal tetapi di luar rentang), atau `cheapest_in_month`
  (cadangan termurah sebulan). `note` menyebut tanggal penawaran yang
  sesungguhnya bila bukan `requested_date`.
- `backend/src/scraper/orchestrator.py`: `scrape_transportation`/`scrape_flights`
  menerima `date_to` dan meneruskannya ke provider.
- `backend/src/main.py`: meneruskan `date_to=request.dateTo` ke orkestrator.
- `frontend/app/api/tickets/search/route.ts`: meneruskan `dateFrom`/`dateTo`
  secara terpisah (sebelumnya `dateTo` dipaksa sama dengan `dateFrom`).
- `frontend/app/components/PriceCard.tsx`: menampilkan **tanggal penawaran**
  pada kartu penerbangan dan menampilkan peringatan bila `price_basis` bukan
  `requested_date`.

**P2 - Hotel: degradasi jujur + tautan resmi**

- `backend/src/providers/travelpayouts_hotels.py` **dihapus** (kode mati).
- `backend/src/providers/deep_link_hotel.py` **baru**:
  `DeepLinkHotelProvider` (`confidence="link_only"`, tanpa kredensial)
  menghasilkan tautan pencarian resmi Booking.com, Agoda, Traveloka, Tiket.com
  dengan destinasi + tanggal, **tanpa harga**.
- `backend/src/providers/registry.py`: Hotellook digantikan `deep_link_hotel`.
- `backend/src/scraper/orchestrator.py`: `scrape_hotels` memisahkan penawaran
  berharga (`hotels`) dari tautan (`hotel_booking_links`); `hotels` selalu
  kosong tanpa provider harga. `data_source_note` hotel kini menjelaskan
  penutupan Hotellook.
- `backend/src/main.py`: respons `/api/search` dan `/api/itinerary/generate`
  menambah `hotel_booking_links`, `hotel_price_available`, dan `hotel_note`;
  `/api/providers/health` menambah blok `hotels.price_api_available=false`
  beserta alasannya.
- `frontend/app/results/page.tsx`: empty state hotel kini menampilkan alasan
  penutupan + tombol tautan resmi (Booking.com/Agoda/Traveloka/Tiket.com),
  bukan hanya "tidak ada hotel".
- `backend/.env.example`: menegaskan token hanya mengaktifkan harga
  penerbangan; harga hotel tidak tersedia.

## F.4 Kontrak API tambahan

`POST /api/search` (dan `/api/itinerary/generate`):

```
flights[].price_basis         : "requested_date" | "nearby_date" | "cheapest_in_month"
flights[].requested_date_from : tanggal awal yang diminta
flights[].requested_date_to   : tanggal akhir yang diminta
hotels[]                      : selalu [] (tidak ada API harga hotel)
hotel_booking_links[]         : tautan resmi, price=null, confidence="link_only"
hotel_price_available         : false
hotel_note                    : alasan jujur (penutupan Hotellook)
```

`GET /api/providers/health`:

```
hotels.price_api_available = false
hotels.reason              = "API harga hotel Hotellook ditutup permanen ..."
providers[]                = travelpayouts_flights, deep_link_hotel, deep_link_train
```

## F.5 Bukti runtime (server nyata, 17 Okt 2026)

```
GET /api/providers/health
  travelpayouts_flights  configured=True
  deep_link_hotel        configured=True
  deep_link_train        configured=True
  hotels.price_api_available = False

POST /api/search  {Jakarta -> Yogyakarta, 2026-11-02..04}
  live=True  data_source=live_external  source_verified=True  is_simulated=False
  flights=1  hotels=0  hotel_booking_links=4
  IU312 08:30  tanggal=2026-11-26  requested=2026-11-02..2026-11-04
         basis=cheapest_in_month  harga=Rp 1.761.602  confidence=indicative
         note: "...Tanggal penawaran (2026-11-26) adalah tarif TERMURAH pada
                bulan tersebut - BUKAN rentang tanggal yang Anda cari."
  hotel_booking_links: Booking.com / Agoda / Traveloka / Tiket.com (price kosong)

GET /api/tickets/search (route frontend)
  dateFrom=2026-11-02 dateTo=2026-11-04  hotel_booking_links=4
  Halaman / , /search , /results , /itinerary -> HTTP 200 (Ready 1.5s, tanpa panic)
```

## F.6 Hasil test suite (setelah P1 + P2)

```
backend : pytest -q          -> 183 passed, 0 skipped, 0 errors
frontend: npm test           -> 34 passed
frontend: npx tsc --noEmit   -> exit 0
```

Tes baru: `price_basis` = `requested_date` (dalam rentang), `cheapest_in_month`
(cadangan + catatan "TERMURAH"), `nearby_date` (di luar rentang); tidak ada lagi
provider harga hotel dan `deep_link_hotel` selalu tersedia; `scrape_hotels`
memberi tautan resmi tanpa harga dan `data_source_note` menyebut Hotellook.

**Perbaikan ketahanan tes:** beberapa tes lama mengasumsikan "tanpa provider"
tetapi memakai `get_config()` sehingga **ikut membaca `.env`**. Begitu token
diisi, tes itu memanggil jaringan nyata dan gagal. Tes kini menetralkan
kredensial secara eksplisit (`AppConfig(providers=ProviderConfig())`), jadi
hasilnya deterministik dan tidak bergantung pada env pengembang.

## F.7 Batasan jujur yang tersisa

1. Harga penerbangan tetap **indikatif** (agregat Travelpayouts), dan sering
   berupa tarif **termurah sebulan** - sekarang ditandai `cheapest_in_month`
   + tanggal sesungguhnya ditampilkan, tetapi harga untuk tanggal yang persis
   diminta belum tentu tersedia di API gratis ini.
2. **Harga hotel tidak akan pernah muncul** sampai ada vendor API hotel
   (Booking.com/Trip.com dll.) yang diintegrasikan; UI sudah jujur soal ini.
3. Google Places (foto/rating) masih nonaktif tanpa `GOOGLE_PLACES_API_KEY`.
4. Ollama tidak terpasang di mesin ini; jalur aktif tetap `itinerary_source="template"`.
5. ~~`HTTP_USER_AGENT` di `.env` masih memuat kontak placeholder
   (`nama-anda@example.com`)~~ **SUDAH DIPERBAIKI** - lihat LAMPIRAN G.

## F.8 Cakupan pencarian (catatan jujur)

- Asal & tujuan di form **bukan daftar tertutup**: keduanya `input type=text`;
  "Jakarta"/"Yogyakarta" hanyalah nilai awal, dan chip "Cepat/Populer" adalah
  pintasan. Konstanta `POPULAR_CITIES` di `SearchForm.tsx` tidak terpakai.
- **Harga pesawat** hanya untuk kota di peta IATA (`iata.py`, 49 entri) - kota
  lain ditolak dengan pesan jujur "Kode IATA tidak ditemukan".
- **Kereta & hotel** hanya tautan resmi, berlaku untuk kota mana pun.
- **Wisata & kuliner** berlaku untuk kota Indonesia mana pun
  (`countrycodes=id`), dengan catatan pada LAMPIRAN G.


# LAMPIRAN G - Bug User-Agent memblokir tempat destinasi baru (17 Okt 2026)

## G.1 Gejala

Destinasi yang **belum pernah** dicari tampil kosong dan terus berstatus
"Data tempat wisata & kuliner sedang diambil dari OpenStreetMap", sementara
destinasi yang sudah tercache (mis. Yogyakarta) normal. Kesan yang muncul:
"aplikasi hanya jalan untuk kota yang sudah ada di sistem".

## G.2 Akar masalah

`HTTP_USER_AGENT` di `backend/.env` berisi kontak **placeholder**
(`TravelOS/1.0 (kontak: nama-anda@example.com)`). Nominatim (kebijakan OSM)
menolaknya dengan **HTTP 403**:

```
UA .env (nama-anda@example.com)          -> 403
UA TravelOS/1.0 (+https://github.com/travel-os) -> 200  (hasil=1)
UA Mozilla generik                       -> 200  (hasil=1)
```

Karena geocoding gagal, `ensure_destination` tidak mendapat koordinat, sehingga
Overpass tidak pernah dijalankan untuk destinasi baru. Cache lama tetap tampil
karena tidak butuh geocoding.

## G.3 Perbaikan

- `backend/.env` & `backend/.env.example`: `HTTP_USER_AGENT` diganti menjadi
  `TravelOS/1.0 (+https://github.com/travel-os)` (tanpa email placeholder),
  plus peringatan agar tidak memakai alamat `*@example.com`.
- Backend di-restart (env dibaca saat start).

## G.4 Bukti setelah perbaikan (server nyata)

```
geocode: Maumere -> OK (-8.6255, 122.2205) | Wakatobi -> OK (-5.3157, 123.585)

/api/search Maumere  (panggilan 1) -> attractions=0  loading=True   (memicu ambil)
/api/search Maumere  (panggilan 2) -> attractions=8  culinary=16  verified=True
/api/search Wakatobi (panggilan 2) -> attractions=5  verified=True
/api/search Yogyakarta             -> attractions=40 culinary=40  (tanpa regresi)
```

Tes: `pytest -q -> 183 passed`.

## G.5 Catatan jujur

1. Geocoding dibatasi `countrycodes=id`, jadi **hanya destinasi Indonesia**.
   Nama asing dapat keliru cocok dengan tempat lokal bernama sama
   (mis. "Tokyo" cocok dengan sebuah jalan di Samarinda) - ini perilaku
   Nominatim, bukan data karangan.
2. Pengambilan Overpass untuk daerah terpencil bisa lambat / gagal sementara;
   UI menampilkan status "sedang diambil" + tombol muat ulang, bukan data
   karangan.
3. `POPULAR_CITIES` di `SearchForm.tsx` masih dead code (tidak dipakai).




# LAMPIRAN H - FASE 4: Ketahanan & Observability (22 Okt 2026)

## H.1 Prinsip

1. **Kegagalan satu provider tidak boleh memperlambat seluruh pencarian.**
   Timeout per jenis provider + retry terbatas + circuit breaker.
2. **Retry hanya untuk kegagalan transien** (timeout, jaringan putus,
   HTTP 429/5xx). Kesalahan konfigurasi (token salah, 401/403/404) langsung
   dilaporkan tanpa diulang — tidak menghabiskan kuota.
3. **Observability tidak boleh mengubah kebenaran data.** Metrik hanya
   mencatat apa yang terjadi; provider yang gagal tetap `ok=false` dan tidak
   menghasilkan harga karangan.

## H.2 Perubahan kode

| Berkas | Isi |
|---|---|
| `backend/src/providers/resilience.py` (baru) | `CircuitBreaker` (closed → open → half_open), `CircuitBreakerRegistry`, `RetryPolicy` (exponential backoff + cap), `is_retryable()`, `run_with_retry()` |
| `backend/src/observability.py` (baru) | `log_event()` (satu baris JSON), `ProviderMetrics` & `MetricsRegistry` (calls/sukses/gagal/retry/timeout/latency/error terakhir) |
| `backend/src/scraper/orchestrator.py` | Breaker per provider, retry transien, timeout proporsional, `providers_status()`, `resilience_info()`, log event terstruktur |
| `backend/src/providers/base.py` | `ProviderStatus` menambah `attempts`, `breaker_state`, `skipped`, `timeout_seconds` |
| `backend/src/config.py` | Konfigurasi timeout per jenis, retry, dan breaker (env) |
| `backend/src/main.py` | `GET /api/providers/health` mengembalikan state breaker + metrik + kebijakan aktif |
| `frontend/app/api/providers/health/route.ts` (baru) | Proxy server-side ke backend (URL backend tidak diekspos) |
| `frontend/app/lib/providerHealth.ts` (baru) | Logika murni: normalisasi state, label jujur, ringkasan, format latency |
| `frontend/app/status/page.tsx` (baru) | Panel **Kesehatan Sumber Data** (auto-refresh 30 dtk) |
| `frontend/app/components/Navigation.tsx` | Menu **Status** |
| `backend/tests/test_resilience.py` (baru) | 16 tes breaker/retry/timeout/metrik/log |
| `frontend/tests/provider-health.test.mjs` (baru) | 10 tes logika panel status |

## H.3 Konfigurasi baru (`backend/.env`)

```env
PROVIDER_TIMEOUT_SECONDS=8            # fallback
PROVIDER_TIMEOUT_FLIGHT_SECONDS=10    # jaringan provider
PROVIDER_TIMEOUT_TRAIN_SECONDS=5      # tautan resmi (tanpa jaringan)
PROVIDER_TIMEOUT_HOTEL_SECONDS=6
PROVIDER_RETRY_ATTEMPTS=1             # total percobaan = 1 + retry
PROVIDER_RETRY_BACKOFF_SECONDS=0.5
PROVIDER_RETRY_MAX_BACKOFF_SECONDS=4
PROVIDER_BREAKER_FAILURES=3
PROVIDER_BREAKER_RECOVERY_SECONDS=60
```

Semua nilai punya default aman; tidak ada kredensial baru yang diperlukan.

## H.4 Bukti runtime (server nyata, 22 Okt 2026)

```
GET /api/providers/health
  → providers[].breaker.state = "closed"
  → providers[].metrics = {calls, successes, failures, retries, timeouts,
                            average_latency_ms, success_rate, last_error, ...}
  → providers[].available = true
  → resilience.timeouts_seconds = {"flight": 10.0, "train": 5.0, "hotel": 6.0}
  → resilience.breaker_failure_threshold = 3

POST /api/search (Jakarta → Bandung)
  → providers_status[flight].attempts = 1, timeout_seconds = 10.0
  → providers_status[train].attempts = 1, timeout_seconds = 5.0
  → providers_status[hotel].attempts = 1, timeout_seconds = 6.0
  → data_source = "no_live_provider" (tetap jujur; tidak ada harga karangan)
```

Log terstruktur yang benar-benar tercetak:

```json
{"event": "provider_call", "provider": "travelpayouts_flights", "kind": "flight",
 "ok": true, "latency_ms": 1115, "offer_count": 0, "attempts": 1,
 "timeout_seconds": 10.0, "breaker_state": "closed", "ts": "..."}

{"event": "provider_aggregate", "kinds": ["flight", "train"], "called": 2,
 "ok": 2, "failed": 0, "skipped": 0, "offers": 3, "ts": "..."}
```

Saat transien, log `provider_retry` mencatat `next_attempt`, `delay_seconds`,
dan `error` asli. Saat breaker terbuka, log `provider_skipped` mencatat
`reason="circuit_open"` + `retry_after_seconds`.

## H.5 Hasil test suite (setelah Fase 4)

```
backend : pytest -q        → 199 passed
frontend: npm test         → 44 passed
frontend: npx tsc --noEmit → exit 0
```

Tes baru mencakup: breaker membuka setelah ambang, half-open hanya satu uji,
gagal saat half-open membuka kembali, retry hanya untuk 5xx/429/timeout,
kesalahan konfigurasi tidak diulang, timeout proporsional per jenis provider,
metrik & log JSON, serta label UI yang tidak pernah mengklaim sehat palsu.

## H.6 Batasan jujur Fase 4

1. **Metrik bersifat in-memory** — hilang saat backend restart dan tidak
   dibagi antar worker. Ini disengaja (tanpa database tambahan); panel
   menampilkan waktu "terakhir diperiksa" agar tidak disalahartikan sebagai
   riwayat permanen.
2. **`/api/providers/health` tidak memanggil jaringan.** Ia melaporkan state
   terakhir, bukan probe langsung — supaya membuka panel tidak menghabiskan
   kuota provider. Gunakan pencarian nyata untuk memperbarui metrik.
3. **Circuit breaker per proses.** Bila backend dijalankan dengan banyak
   worker, tiap worker punya state sendiri.
4. **Fase 4 hanya mencakup provider tiket.** Overpass/Nominatim sudah punya
   retry + mirror + cache sendiri (Fase 2); metriknya belum disatukan ke panel.
5. **Belum ada alerting/notifikasi otomatis** saat breaker terbuka; status
   hanya terlihat di panel dan log. Notifikasi harga tetap terpisah di
   `price_monitor`.


# LAMPIRAN I — Repository hygiene (Fase 5, 4 Des 2026)

## I.1 Konteks

Setelah Fase 0–4 selesai, masih ada sisa artefak dari fase awal yang tidak
dipakai dan berpotensi membingungkan (mis. entrypoint lama, venv rusak, berkas
database kosong). Tidak ada fitur baru di fase ini; tujuannya hanya
menstabilkan dan merapikan repositori.

## I.2 Yang dihapus

| Item | Alasan |
|---|---|
| `backend/main.py` | Entrypoint **lama** (berisi logika data simulasi). Tidak diimpor siapa pun; seluruh test memakai `src.main`. Semua dokumentasi & Docker memakai `src.main:app`. |
| `backend/venv/` | Virtualenv rusak (dibuat di Linux/WSL, `python.exe` menunjuk `/usr/bin/python.exe`). Virtualenv yang benar adalah `.venv` (CPython 3.12.15). |
| `backend/data/travel_os.db` | Berkas 0 byte tanpa tabel. Database aktif adalah `data/travelos.db`. |
| `backend/uv` | File 0 byte sisa perintah, bukan binary/direktori. |
| `frontend/app/components/VisualItineraryDisplay.tsx` | Dead code (tidak diimpor) yang membuat test anti-fabrikasi gagal karena masih ada. |

## I.3 Hasil verifikasi setelah pembersihan

```
backend : pytest -q          -> 206 passed, 5 warnings, 0 errors
frontend: npx tsc --noEmit   -> exit 0
frontend: npm test           -> 44 passed, 0 failed
```

Warnings backend hanya berasal dari dependensi (`starlette`/`pytesseract`) dan
`datetime.utcnow()` pada endpoint foto Google — bukan kegagalan test.

## I.4 Yang sengaja TIDAK dihapus (butuh keputusan Anda)

Beberapa berkas masih berupa skrip generator sekali-pakai atau arsip, dan
**tidak** dihapus agar tidak menghilangkan pekerjaan yang mungkin masih Anda
butuhkan:

- `backend/write_all_db_files.py`, `create_*.py`, `step1.py`, `step2.py`,
  `temp_writer*.py`, `make_*.py`, `recreate_notifier.py`
- `_create_files.py`, `create_database_module.py`, `create_frontend_files.py`,
  `generate_frontend.js`, `write_encryption.py` (root proyek)
- `Travel OS.rar` (di luar repo)

Bila ingin, berkas-berkas itu bisa dipindahkan ke folder `scripts/` atau
dihapus pada langkah berikutnya.






