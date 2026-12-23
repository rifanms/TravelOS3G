# Online tanpa Docker
Travel OS: Next.js (frontend) + FastAPI (backend). Database SQLite ada di dalam
folder `backend/data`, jadi backend butuh disk persisten.

## 1. Backend di Render
- New > Web Service, hubungkan repo GitHub Anda.
- Root Directory: `backend`
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/health`
- Environment: isi bila punya `TRAVELPAYOUTS_TOKEN`, `GOOGLE_PLACES_API_KEY`,
  dan `HTTP_USER_AGENT`.
- (Opsional) tambahkan Disk persisten, mount di `/opt/render/project/src/backend/data`
  agar riwayat & tempat tidak hilang saat redeploy.
- Catat URL publiknya, mis. `https://travelos-backend.onrender.com`.

## 2. Frontend di Vercel
- Import repo yang sama, Root Directory: `frontend`.
- Framework: Next.js (build otomatis).
- Environment Variable: `BACKEND_URL=https://travelos-backend.onrender.com`
  (sisi server saja, JANGAN pakai prefix NEXT_PUBLIC_).
- Deploy, lalu buka domain Vercel Anda.

`render.yaml` berisi blueprint yang sama bila ingin deploy otomatis di Render.
