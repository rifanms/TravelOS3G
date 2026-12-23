'use client';

import { useState } from 'react';
import { minimumSearchLoading } from '../lib/search-loading';
import { useRouter } from 'next/navigation';
import SearchForm from '../components/SearchForm';
import TravelLoading, { type TravelMode } from '../components/TravelLoading';
import { AlertCircle } from 'lucide-react';

export default function SearchPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<TravelMode>('all');
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (formData: any) => {
    if (loading) return;
    setMode((formData.transportType as TravelMode) || 'all');
    setLoading(true);
    const minimumLoading = minimumSearchLoading();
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
      await minimumLoading;
      router.push('/results');
    } catch (err: any) {
      await minimumLoading;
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
      <div className="relative max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl md:text-5xl font-black text-zinc-900 dark:text-white tracking-tight">
            Cari Tiket & Bandingkan Harga
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400 text-sm md:text-base mt-2 max-w-xl mx-auto leading-relaxed">
            Bandingkan tiket kereta api dan pesawat untuk menemukan harga termurah, serta temukan rekomendasi penginapan, wisata, dan kuliner khas terbaik.
          </p>
        </div>

        <SearchForm onSearch={handleSearch} pending={loading} />

        {loading && (
          <TravelLoading
            mode={mode}
            variant="overlay"
            label="Mencari tiket dan penginapan…"
            detail="Memeriksa tiket dan rekomendasi untuk rute Anda."
          />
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