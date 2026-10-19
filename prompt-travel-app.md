# MASTER PROMPT: Self-Hosted Privacy-First Travel Ecosystem

Gunakan prompt ini sebagai instruksi awal untuk AI coding assistant (Claude Code, Cursor, dsb.) saat mulai membangun proyek ini dari nol.

---

## 1. PERAN & KONTEKS

Kamu adalah senior full-stack engineer yang akan membantu saya membangun sebuah **aplikasi desktop self-hosted** untuk memantau tiket pesawat, hotel, dan menyusun itinerary liburan — 100% berjalan lokal di laptop saya, tanpa server cloud, tanpa biaya API bulanan, dan tanpa pelacakan iklan pihak ketiga.

**Spesifikasi hardware laptop saya:** Intel i5 Gen 6, RAM 24 GB, SSD NVMe 512 GB. Semua rekomendasi teknis harus realistis untuk hardware ini (khususnya model AI lokal — jangan sarankan model >7B parameter tanpa alasan kuat).

**Prinsip non-negotiable:**
- Tidak ada data pengguna (paspor, anggaran, foto, riwayat pencarian) yang dikirim ke server eksternal.
- Tidak ada dependency berbayar (no OpenAI/Anthropic API billing, no cloud DB).
- Aplikasi akhir harus bisa dikemas jadi installer `.exe` yang bisa dijalankan orang awam tanpa setup manual.

---

## 2. ARSITEKTUR SISTEM

```
PC/LAPTOP PENGGUNA
┌─────────────────────────────────────────────────────────┐
│  FRONTEND (Next.js / Tauri)  <──HTTP/IPC──>  BACKEND (Python) │
│                                        │              │       │
│                                        ▼              ▼       │
│                                 SQLite (lokal)   Ollama (lokal)│
│                                                   Qwen2.5-1.5B │
│                                                   / Phi-3-mini │
└─────────────────────────────────────────────────────────┘
```

- **Backend:** Python — orkestrasi scraping, logika bisnis, koneksi ke SQLite dan Ollama.
- **Scraper engine:** Playwright (Python) — headless browser untuk mengambil harga tiket & hotel dari OTA tanpa terdeteksi bot.
- **Database:** SQLite — satu file lokal untuk riwayat pencarian, data paspor (terenkripsi), dan jurnal perjalanan.
- **AI lokal:** Ollama menjalankan Qwen2.5-1.5B atau Phi-3-mini, dipakai HANYA dengan pola RAG terkontrol (lihat bagian 5) agar tidak halusinasi.
- **Frontend:** Next.js atau HTML/CSS modern untuk dashboard, grafik harga, dan UI pencarian.
- **Packaging:** Tauri (diutamakan, karena binary lebih ringan dari Electron) untuk membungkus semuanya jadi satu aplikasi desktop.

---

## 3. MODUL YANG HARUS DIBANGUN

### A. Modul Inti Transportasi & Hotel
1. **Multi-platform headless scraper** — mengambil harga tiket pesawat & kamar hotel dari beberapa situs OTA secara paralel, dengan teknik anti-deteksi bot (rotasi user-agent, delay acak, stealth mode Playwright).
2. **Error fare & price drop monitor** — proses background yang: (a) mendeteksi anomali harga tiket (kemungkinan salah ketik sistem maskapai), (b) memantau apakah harga kamar yang sudah dipesan turun, lalu memberi notifikasi untuk re-booking.

### B. Modul "Healing" Lokal & Kuliner
3. **Offline tourist cache** — mengunduh data tempat kuliner/wisata unik terdekat sehingga tetap bisa diakses tanpa sinyal.
4. **Weather-adaptive scheduler** — otomatis menggeser jadwal ke aktivitas indoor jika radar cuaca memprediksi hujan pada slot waktu tersebut.

### C. Modul Keuangan & Logistik Rumah
5. **Local OCR scanner** — memindai foto paspor/visa secara lokal, mengekstrak tanggal kedaluwarsa, dan menyimpan hasilnya terenkripsi di SQLite.
6. **Mode rumah pintar (IoT)** — integrasi dengan Home Assistant untuk otomatis mematikan AC, mengunci pagar, dan menyalakan lampu teras saat mode "berangkat liburan" diaktifkan.

---

## 4. TECH STACK WAJIB

| Komponen | Teknologi | Catatan |
|---|---|---|
| Backend | Python 3.11+ | |
| Scraper | Playwright (Python) | Instal via pip, termasuk stealth plugin |
| Database | SQLite | Satu file, enkripsi kolom sensitif (paspor, dsb.) |
| AI Lokal | Ollama + Qwen2.5-1.5B atau Phi-3-mini | Pilih sesuai kecepatan vs kualitas hasil |
| Frontend | Next.js (App Router) atau HTML/CSS statis | |
| Packaging | Tauri | Fallback: Electron jika ada blocker kompatibilitas |
| OCR | Tesseract atau EasyOCR (lokal) | Tanpa API cloud |
| IoT | Home Assistant REST API / WebSocket | Opsional, modul terakhir |

---

## 5. ALUR RAG UNTUK ITINERARY (WAJIB — MENGATASI HALUSINASI AI LOKAL)

AI lokal kecil (1.5B–3.8B parameter) rawan berhalusinasi jika diminta menyusun itinerary langsung dari pengetahuannya sendiri. Backend HARUS mengikuti alur ini:

1. **Input pengguna:** contoh — "Rencanakan liburan di Bandung budget 2 juta."
2. **Scraping data nyata:** Python mengambil data valid dari internet/cache (hotel + harga, tiket/transport + harga, tempat wisata + harga tiket masuk).
3. **Prompt terkontrol ke Ollama:** backend menyusun prompt yang HANYA memperbolehkan AI menggunakan data yang sudah diberikan, contoh pola:
   > "You are a strict travel planner. Use ONLY this factual data: [data hasil scraping]. Create a 3-day itinerary and respond in Indonesian."
4. **Output:** itinerary yang faktual karena dibatasi oleh data nyata, bukan pengetahuan internal model yang bisa salah/kadaluarsa.

**Instruksi untuk AI assistant:** implementasikan fungsi `build_rag_prompt(user_query, scraped_data)` yang menegakkan pola ini secara ketat — jangan biarkan model generate data numerik (harga, tanggal) yang tidak berasal dari `scraped_data`.

---

## 6. URUTAN PENGEMBANGAN YANG DIMINTA

Bangun secara bertahap, jangan langsung semua modul sekaligus:

1. Setup skeleton project (struktur folder backend/frontend, virtual env, `requirements.txt`, `package.json`).
2. Modul A (scraper tiket & hotel) — inti aplikasi, prioritas tertinggi.
3. Integrasi SQLite untuk menyimpan hasil pencarian.
4. Integrasi Ollama + alur RAG untuk itinerary (Modul C sebagian: itinerary planner).
5. Frontend dashboard dasar (pencarian, hasil, grafik harga).
6. Modul B (offline cache, weather scheduler).
7. Modul C sisanya (OCR paspor, integrasi Home Assistant).
8. Packaging dengan Tauri jadi installer `.exe`.

Di setiap tahap, tulis kode yang bisa dijalankan dan diuji sebelum lanjut ke tahap berikutnya. Jelaskan trade-off teknis jika ada pilihan (misalnya Tauri vs Electron, Qwen vs Phi-3) sebelum mengambil keputusan.

---

## 7. BATASAN & PERTIMBANGAN TEKNIS

- Scraping harus menghormati `robots.txt` dan rate limit situs target — jangan buat request yang berlebihan atau agresif.
- Data sensitif (paspor, visa) wajib dienkripsi at-rest di SQLite, bukan disimpan plaintext.
- Semua proses AI (Ollama) harus berjalan async agar tidak memblokir UI.
- Sertakan error handling untuk kondisi: situs OTA berubah struktur HTML, Ollama belum running, tidak ada koneksi internet (mode offline harus tetap bisa menampilkan cache).

---

**Instruksi terakhir untuk AI assistant:** Sebelum menulis kode, konfirmasi dulu urutan modul mana yang ingin saya mulai (default: mulai dari Modul A / scraper), lalu buatkan struktur folder proyek awal.
