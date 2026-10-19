'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import SearchForm from '../components/SearchForm';
import { Compass, AlertCircle, Sparkles } from 'lucide-react';

export default function SearchPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (formData: any) => {
    setLoading(true);
    setError(null);

    const payload = {
      origin: formData.origin || 'Jakarta',
      destination: formData.destination,
      dateFrom: formData.dateFrom,
      dateTo: formData.dateTo,
      transportType: formData.transportType || 'all',
    };

    try {
      // Satu jalur saja: route handler Next.js (/api/tickets/search) yang
      // mem-proxy ke backend FastAPI. Bila backend offline atau tidak ada
      // provider live, hasilnya KOSONG + pesan jujur (tidak ada fabrikasi
      // lokal). Panggilan langsung ke backend dari browser dihapus agar
      // tidak pernah ada dua request untuk satu pencarian.
      const response = await fetch('/api/tickets/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => null);
        const detail = errJson?.detail;
        const message = Array.isArray(detail)
          ? detail
              .map((d: any) => d?.msg || JSON.stringify(d))
              .join('; ')
          : detail || errJson?.error || 'Gagal memproses pencarian tiket';
        throw new Error(message);
      }

      const data = await response.json();
      sessionStorage.setItem('searchResults', JSON.stringify(data));
      sessionStorage.setItem('searchQuery', JSON.stringify(payload));
      router.push('/results');
    } catch (err: any) {
      setError(
        err?.message || 'Layanan tiket sedang tidak tersedia. Silakan coba lagi.'
      );
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative bg-zinc-50 dark:bg-zinc-950 min-h-screen py-10 md:py-16 overflow-hidden">
      {/* 3D Ambient Glows */}
      <div className="absolute top-10 left-1/4 w-80 h-80 bg-blue-500/10 dark:bg-blue-600/15 rounded-full blur-3xl pointer-events-none animate-pulse-glow" />
      <div className="absolute top-60 right-1/4 w-80 h-80 bg-indigo-500/10 dark:bg-indigo-600/15 rounded-full blur-3xl pointer-events-none animate-pulse-glow" />

      <div className="relative max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 dark:bg-zinc-900/90 backdrop-blur-md text-blue-700 dark:text-blue-300 text-xs font-bold mb-3 border border-blue-100 dark:border-blue-900/60 shadow-sm">
            <Compass className="w-3.5 h-3.5 text-blue-600" />
            <span>Jelajahi Berbagai Tujuan di Indonesia</span>
          </div>
          <h1 className="text-3xl md:text-5xl font-black text-zinc-900 dark:text-white tracking-tight">
            Cari Tiket & Bandingkan Harga <span className="bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">3D</span>
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400 text-sm md:text-base mt-2 max-w-xl mx-auto leading-relaxed">
            Bandingkan tiket kereta api dan pesawat untuk menemukan harga termurah, serta temukan rekomendasi penginapan, wisata, dan kuliner khas terbaik.
          </p>
        </div>

        <SearchForm onSearch={handleSearch} />

        {loading && (
          <div className="mt-8 glass-card-3d rounded-3xl p-8 text-center shadow-2xl animate-in fade-in zoom-in-95 duration-200">
            <div className="w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-base font-bold text-zinc-900 dark:text-white">
              Sedang mengambil data dari backend Travel OS...
            </p>
            <p className="text-xs text-zinc-500 mt-1">
              Opsi tiket datang dari provider live (bila token dikonfigurasi); tempat
              wisata &amp; kuliner dari OpenStreetMap. Bila tidak ada provider aktif,
              Travel OS menampilkan hasil kosong beserta tautan resmi — bukan harga
              karangan.
            </p>
          </div>
        )}

        {error && (
          <div className="mt-6 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 rounded-2xl p-4 flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-rose-600 flex-shrink-0" />
            <p className="text-xs sm:text-sm font-medium text-rose-700 dark:text-rose-300">
              {error}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}