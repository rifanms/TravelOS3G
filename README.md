# Travel OS Ecosystem

A privacy-first, locally-running travel planning and management system.

## Overview

Travel OS is a comprehensive travel planning ecosystem that runs entirely on your local machine. All data stays on your device, with zero reliance on paid APIs or cloud services.

## System Requirements

- **Hardware**: Intel i5 Gen 6 or better, 24GB+ RAM, 512GB+ SSD
- **Software**:
 - Python 3.11 or higher
 - Node.js 18 or higher
 - Ollama (for local AI)
 - Tesseract OCR

## Project Structure

```text
Travel OS/
+-- backend/                  # Python FastAPI backend
|   +-- src/                  # Source code
|   |   +-- main.py           # Satu-satunya entrypoint (src.main:app)
|   |   +-- config.py         # Konfigurasi .env terpusat
|   |   +-- providers/        # Provider tiket & deep-link
|   |   +-- places/           # OSM/Overpass + enrichment Google
|   |   +-- itinerary/        # Parser jam buka + scheduler
|   |   +-- ai/               # Ollama + RAG
|   |   +-- database/         # SQLite DAL, schema, encryption
|   |   +-- scraper/          # Orchestrator (scraping nonaktif)
|   |   +-- price_monitor/    # Watchlist & alert
|   |   +-- ocr/ + weather/
|   +-- tests/                # Test backend (pytest)
|   +-- data/                 # SQLite: data/travelos.db
|   +-- .env.example          # Contoh konfigurasi (salin ke .env)
|   +-- requirements.txt
|   +-- README.md
+-- frontend/                 # Next.js frontend (App Router)
|   +-- app/                  # Halaman & route handler proxy
|   |   +-- components/       # Nav, SearchForm, DatePicker, PriceCard, dll.
|   |   +-- lib/              # Proxy backend, validator, provider health
|   |   +-- api/              # Proxy ke backend (tickets, itinerary, ...)
|   +-- tests/                # Test frontend (node --test)
|   +-- package.json
|   +-- README.md
+-- AUDIT_TRAVEL_OS.md        # Riwayat audit & fase perbaikan
+-- docker-compose.yml
+-- README.md                 # This file
+-- .gitignore
```

> Catatan: hanya ada **satu** entrypoint backend, yaitu `src.main:app`.
> Jangan menambahkan `backend/main.py` lagi — file lama tersebut sudah dihapus
> karena berisi logika data simulasi yang tidak dipakai.

## Online (tanpa Docker)

Panduan deploy ke layanan cloud (Render + Vercel) ada di `DEPLOY_ONLINE.md`.
Ringkasnya: backend FastAPI di Render (`BACKEND_URL` publik), frontend Next.js
di Vercel dengan env `BACKEND_URL` menunjuk backend tersebut.

## Quick Start
### Backend Setup

1. Navigate to the backend directory:
 ```bash
 cd backend
 ```bash

2. Create and activate a virtual environment (folder `.venv`):
 ```bash
 python -m venv .venv
 ```
 - Windows: `.venv\Scripts\activate`
 - Linux/Mac: `source .venv/bin/activate`

3. Install dependencies:
 ```bash
 pip install -r requirements.txt
 playwright install
 ```bash

4. Run the backend:
 ```bash
 uvicorn src.main:app --reload
 ```bash

### Frontend Setup

1. Navigate to the frontend directory:
 ```bash
 cd frontend
 ```bash

2. Install dependencies:
 ```bash
 npm install
 ```bash

3. Run the development server:
 ```bash
 npm run dev
 ```bash

4. Open http://localhost:3000

## Verifikasi (status terakhir)

```bash
# Backend (Windows)
cd backend
.venv\Scripts\python -m pytest -q

# Frontend
cd frontend
npx tsc --noEmit
npm test
```

Hasil terakhir: backend **221 passed**, TypeScript frontend **tanpa error**,
dan test frontend **65/65 lulus**.

## Key Features

- **Privacy-First**: All data processing happens locally
- **Zero Paid Dependencies**: Uses only free, open-source software
- **AI-Powered**: Local LLM integration via Ollama
- **Web Scraping**: Automated flight, hotel, and activity discovery
- **Document Processing**: OCR for booking confirmations and documents
- **Resilient Providers**: Proportional timeouts, transient-only retry, and a
  per-provider circuit breaker so one failing source never stalls a search
- **Data Source Health Panel**: `/status` shows provider configuration,
  breaker state, latency, and the last real error (never faked "healthy")

## Technology Stack

### Backend
- FastAPI - Modern Python web framework
- SQLite - Local database
- Playwright - Web scraping and automation
- Ollama - Local AI model integration
- Tesseract - OCR processing
- Cryptography - Data encryption

### Frontend
- Next.js 15+ - React framework with App Router
- TypeScript - Type-safe development
- Tailwind CSS - Utility-first styling

## License

MIT

## Contributing

This is a personal project. Contributions welcome via issues and pull requests.
