'use client';

import { useState } from 'react';
import { minimumSearchLoading } from './lib/search-loading';
import { localDateISO } from './lib/dates';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  Train,
  Plane,
  Tag,
  Utensils,
  Bot,
  Sparkles,
  ShieldCheck,
  Zap,
  Search,
  ArrowRight,
  Layers,
  MapPin,
  AlertCircle
} from 'lucide-react';
import TravelLoading, { type TravelMode } from './components/TravelLoading';

export default function Home() {
  const router = useRouter();
  // Kota asal/tujuan kosong saat baru dibuka: pengguna mengisi sendiri atau
  // memilih rute populer, bukan otomatis Jakarta–Yogyakarta.
  const [quickOrigin, setQuickOrigin] = useState('');
  const [quickDest, setQuickDest] = useState('');
  const [quickTransport, setQuickTransport] = useState<TravelMode>('all');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleQuickSearch = async () => {
    if (!quickOrigin || !quickDest || loading) return;
    setLoading(true);
    const minimumLoading = minimumSearchLoading();
    setError(null);

    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(today.getDate() + 1);
    const returnDate = new Date(today);
    returnDate.setDate(today.getDate() + 4);

    const searchData = {
      origin: quickOrigin,
      destination: quickDest,
      dateFrom: localDateISO(tomorrow),
      dateTo: localDateISO(returnDate),
      transportType: quickTransport,
    };

    try {
      // Satu jalur untuk SEMUA pencarian: route handler Next.js
      // (/api/tickets/search) yang mem-proxy ke backend FastAPI. Bila backend
      // mati atau tidak ada provider live, hasilnya KOSONG + pesan jujur
      // (tanpa fabrikasi lokal). Tidak ada pemanggilan langsung ke backend
      // dari browser.
      const response = await fetch('/api/tickets/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(searchData),
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => null);
        const detail = errJson?.detail;
        const message = Array.isArray(detail)
          ? detail
              .map((d: any) => d?.msg || JSON.stringify(d))
              .join('; ')
          : detail || errJson?.error || 'Pencarian gagal diproses';
        throw new Error(message);
      }

      const data = await response.json();
      sessionStorage.setItem('searchResults', JSON.stringify(data));
      sessionStorage.setItem('searchQuery', JSON.stringify(searchData));
      await minimumLoading;
      router.push('/results');
    } catch (err: any) {
      await minimumLoading;
      console.error('Search error:', err);
      setError(err?.message || 'Gagal terhubung ke layanan pencarian. Coba lagi.');
    } finally {
      setLoading(false);
    }
  };

  const selectPreset = (origin: string, dest: string) => {
    setQuickOrigin(origin);
    setQuickDest(dest);
  };

  return (
    <div className="relative bg-zinc-50 dark:bg-zinc-950 min-h-screen overflow-hidden">
      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 md:py-20">
        {/* HERO SECTION */}
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-white/90 dark:bg-zinc-900/90 text-blue-700 dark:text-blue-300 text-xs font-bold mb-5 border border-blue-100 dark:border-blue-900/60 shadow-md shadow-blue-500/10">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>Platform Komparasi Tiket & Travel OS Terpadu Indonesia</span>
          </div>

          <h1 className="text-4xl sm:text-6xl font-black text-zinc-900 dark:text-white tracking-tight leading-tight mb-5">
            Bandingkan Tiket & Rencanakan Liburan <span className="text-blue-700 dark:text-blue-300">Secara 3D</span>
          </h1>

          <p className="text-base sm:text-lg text-zinc-600 dark:text-zinc-400 mb-9 leading-relaxed">
            Cari tiket <span className="font-bold text-blue-600 dark:text-blue-400">Kereta Api</span> atau <span className="font-bold text-indigo-600 dark:text-indigo-400">Pesawat</span> antar berbagai platform resmi (KAI, Tiket.com, Traveloka), dapatkan harga termurah, dan rancang jadwal liburan dengan asisten cerdas lokal.
          </p>

          <div className="flex flex-wrap gap-4 justify-center">
            <Link
              href="/search"
              className="bg-blue-700 btn-3d-primary text-white font-bold py-3.5 px-8 rounded-2xl transition-colors flex items-center gap-2"
            >
              <Search className="w-4 h-4" />
              <span>Cari Tiket Lengkap</span>
            </Link>
            <Link
              href="/itinerary"
              className="glass-card-3d hover:bg-white dark:hover:bg-zinc-900 text-zinc-800 dark:text-zinc-200 font-bold py-3.5 px-7 rounded-2xl transition-colors flex items-center gap-2.5 group"
            >
              <div className="w-6 h-6 rounded-full overflow-hidden flex-shrink-0 shadow-sm transition-transform">
                <img src="/images/bot-3d.jpg" alt="AI Bot" className="w-full h-full object-cover" />
              </div>
              <span>Itinerary AI 3D</span>
              <ArrowRight className="w-4 h-4 text-blue-600 group-hover:translate-x-1 transition-transform" />
            </Link>
          </div>
        </div>

        {/* QUICK SEARCH WIDGET (3D Glassmorphic Card) */}
        <div className="glass-card-3d rounded-3xl p-6 sm:p-8 max-w-4xl mx-auto mb-16 transform-style-3d shadow-2xl">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-amber-500 to-orange-500 text-white flex items-center justify-center shadow-md">
                <Zap className="w-4 h-4" />
              </div>
              <h2 className="text-lg font-bold text-zinc-900 dark:text-white">
                Pencarian Cepat Tiket & Rekomendasi
              </h2>
            </div>

            <div className="flex gap-1 bg-zinc-100 dark:bg-zinc-800/80 p-1 rounded-xl text-xs font-semibold">
              <button
                type="button"
                onClick={() => setQuickTransport('all')}
                className={`min-h-8 px-3 py-1.5 rounded-lg transition-colors cursor-pointer ${
                  quickTransport === 'all'
                    ? 'bg-white dark:bg-zinc-900 text-blue-700 dark:text-blue-300 shadow-sm font-bold'
                    : 'text-zinc-700 dark:text-zinc-300 hover:text-zinc-900 dark:hover:text-white'
                }`}
              >
                Semua
              </button>
              <button
                type="button"
                onClick={() => setQuickTransport('train')}
                className={`min-h-8 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer ${
                  quickTransport === 'train'
                    ? 'bg-white dark:bg-zinc-900 text-blue-700 dark:text-blue-300 shadow-sm font-bold'
                    : 'text-zinc-700 dark:text-zinc-300 hover:text-zinc-900 dark:hover:text-white'
                }`}
              >
                <Train className="w-3.5 h-3.5" />
                <span>Kereta</span>
              </button>
              <button
                type="button"
                onClick={() => setQuickTransport('flight')}
                className={`min-h-8 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer ${
                  quickTransport === 'flight'
                    ? 'bg-white dark:bg-zinc-900 text-blue-700 dark:text-blue-300 shadow-sm font-bold'
                    : 'text-zinc-700 dark:text-zinc-300 hover:text-zinc-900 dark:hover:text-white'
                }`}
              >
                <Plane className="w-3.5 h-3.5" />
                <span>Pesawat</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-7 gap-3">
            <div className="md:col-span-3">
              <label className="block text-xs font-semibold text-zinc-600 dark:text-zinc-400 mb-1">
                Kota Asal
              </label>
              <div className="relative">
                <MapPin className="absolute left-3 top-3 w-4 h-4 text-blue-600" />
                <input
                  type="text"
                  value={quickOrigin}
                  onChange={(e) => setQuickOrigin(e.target.value)}
                  placeholder="Contoh: Jakarta"
                  className="w-full pl-9 pr-3.5 py-2.5 border border-[var(--travel-field-edge)] rounded-xl bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none shadow-sm"
                />
              </div>
            </div>

            <div className="md:col-span-3">
              <label className="block text-xs font-semibold text-zinc-600 dark:text-zinc-400 mb-1">
                Kota Tujuan
              </label>
              <div className="relative">
                <MapPin className="absolute left-3 top-3 w-4 h-4 text-indigo-600" />
                <input
                  type="text"
                  value={quickDest}
                  onChange={(e) => setQuickDest(e.target.value)}
                  placeholder="Contoh: Yogyakarta, Bali, Bandung"
                  className="w-full pl-9 pr-3.5 py-2.5 border border-[var(--travel-field-edge)] rounded-xl bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none shadow-sm"
                />
              </div>
            </div>

            <div className="md:col-span-1 flex items-end">
              <button
                onClick={handleQuickSearch}
                disabled={loading}
                className="bg-blue-700 w-full btn-3d-primary text-white font-bold py-2.5 px-4 rounded-xl transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {loading ? (
                  <TravelLoading
                    mode={quickTransport}
                    variant="inline"
                    label=""
                    className="text-white"
                  />
                ) : (
                  <Search className="w-4 h-4" />
                )}
              </button>
            </div>
          </div>

          {/* Preset Rute Populer */}
          <div className="mt-4 pt-3 border-t border-zinc-100 dark:border-zinc-800 flex flex-wrap items-center gap-2 text-xs">
            <span className="text-zinc-600 dark:text-zinc-300 font-medium">Rute Populer:</span>
            {[
              { origin: 'Jakarta', dest: 'Yogyakarta', label: 'Jakarta → Yogyakarta' },
              { origin: 'Jakarta', dest: 'Bali', label: 'Jakarta → Bali' },
              { origin: 'Jakarta', dest: 'Bandung', label: 'Jakarta → Bandung' },
              { origin: 'Jakarta', dest: 'Surabaya', label: 'Jakarta → Surabaya' },
              { origin: 'Surabaya', dest: 'Malang', label: 'Surabaya → Malang' },
            ].map((r, i) => (
              <button
                key={i}
                type="button"
                onClick={() => selectPreset(r.origin, r.dest)}
                className="min-h-8 px-2.5 py-1 rounded-lg bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 transition-colors cursor-pointer"
              >
                {r.label}
              </button>
            ))}
          </div>

          {error && (
            <div className="mt-4 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 rounded-2xl p-4 flex items-center gap-3">
              <AlertCircle className="w-5 h-5 text-rose-600 flex-shrink-0" />
              <p className="text-xs sm:text-sm font-medium text-rose-700 dark:text-rose-300">
                {error}
              </p>
            </div>
          )}
        </div>

        {/* 3D FEATURES GRID */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-[1.2fr_1fr_1fr_1fr] gap-6 mb-16">
          <Link
            href="/search"
            className="group card-3d glass-card-3d rounded-3xl p-6 hover:border-blue-500/50 transition-colors block"
          >
            <div className="bg-blue-700 w-12 h-12 rounded-2xl text-white flex items-center justify-center shadow-lg shadow-blue-500/25 mb-5 transition-transform">
              <Train className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-black text-zinc-900 dark:text-white mb-2">
              Kereta & Pesawat
            </h3>
            <p className="text-xs sm:text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Bandingkan opsi tiket kereta (KAI, Whoosh) dan penerbangan domestik untuk rute di Indonesia dari provider live (harga indikatif bila berasal dari cache partner). Bila tidak ada provider aktif, Travel OS menampilkan tautan resmi tanpa mengarang harga.
            </p>
          </Link>

          <Link
            href="/search"
            className="group card-3d glass-card-3d rounded-3xl p-6 hover:border-emerald-500/50 transition-colors block"
          >
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-600 text-white flex items-center justify-center shadow-lg shadow-emerald-500/25 mb-5 transition-transform">
              <Tag className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-black text-zinc-900 dark:text-white mb-2">
              Bandingkan Harga
            </h3>
            <p className="text-xs sm:text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Algoritma pembanding otomatis menemukan tiket paling terjangkau antar platform seperti KAI, Tiket.com, dan Traveloka.
            </p>
          </Link>

          <Link
            href="/search"
            className="group card-3d glass-card-3d rounded-3xl p-6 hover:border-amber-500/50 transition-colors block"
          >
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-amber-500 to-orange-600 text-white flex items-center justify-center shadow-lg shadow-amber-500/25 mb-5 transition-transform">
              <Utensils className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-black text-zinc-900 dark:text-white mb-2">
              Wisata & Kuliner Khas
            </h3>
            <p className="text-xs sm:text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Rekomendasi hotel terbaik, tempat wisata unggulan, dan kuliner legendaris yang wajib dicoba di kota tujuan Anda.
            </p>
          </Link>

          <Link
            href="/itinerary"
            className="group card-3d glass-card-3d rounded-3xl p-6 hover:border-purple-500/50 transition-colors block"
          >
            <div className="w-12 h-12 rounded-2xl bg-blue-700 text-white flex items-center justify-center shadow-lg shadow-purple-500/25 mb-5 transition-transform">
              <Bot className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-black text-zinc-900 dark:text-white mb-2">
              Itinerary AI 3D
            </h3>
            <p className="text-xs sm:text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Susun jadwal liburan harian terstruktur dengan asisten cerdas yang berjalan sepenuhnya secara lokal di komputer Anda.
            </p>
          </Link>
        </div>

        {/* 3D INFO BANNER */}
        <div className="glass-card-3d rounded-3xl p-8 border border-white/60 dark:border-zinc-800 text-center relative overflow-hidden">
          <div className="w-10 h-10 rounded-2xl bg-blue-600 text-white flex items-center justify-center mx-auto mb-3 shadow-lg shadow-blue-500/25">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <p className="text-xs font-bold  text-blue-600 dark:text-blue-400 mb-1">
            Privasi Terjaga 100%
          </p>
          <h4 className="text-lg font-black text-zinc-900 dark:text-white mb-2">
            Data Perjalanan Anda Berjalan Sepenuhnya di Laptop/Komputer Lokal
          </h4>
          <p className="text-xs sm:text-sm text-zinc-500 dark:text-zinc-400 max-w-xl mx-auto leading-relaxed">
            Semua proses pencarian tiket, pembandingan harga, dan pembuatan itinerary dijalankan langsung di mesin lokal tanpa mengirim riwayat privasi Anda ke pihak ketiga.
          </p>
        </div>
      </div>

      {loading && (
        <TravelLoading
          mode={quickTransport}
          variant="overlay"
          label={
            quickTransport === 'train'
              ? 'Kereta sedang berangkat...'
              : quickTransport === 'flight'
                ? 'Pesawat sedang lepas landas...'
                : 'Kereta & pesawat sedang berangkat...'
          }
          detail={`Mencari tiket ${quickOrigin} → ${quickDest} dari provider live. Bila tidak ada provider aktif, Travel OS menampilkan hasil kosong beserta tautan resmi — bukan harga karangan.`}
        />
      )}
    </div>
  );
}
