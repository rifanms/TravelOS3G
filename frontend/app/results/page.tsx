'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import PriceCard from '../components/PriceCard';
import {
  Train,
  Plane,
  Building2,
  Utensils,
  Landmark,
  MapPin,
  Clock,
  Star,
  ExternalLink,
  Sparkles,
  ArrowRight,
  Filter,
  CheckCircle2,
  Tag,
  AlertTriangle,
} from 'lucide-react';
import { sanitizeAndValidateTrainList } from '../lib/trainValidator';

export default function ResultsPage() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [query, setQuery] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'all' | 'transport' | 'hotel' | 'attraction' | 'culinary'>('all');
  const [transportFilter, setTransportFilter] = useState<'all' | 'train' | 'flight'>('all');
  const [notification, setNotification] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    try {
      const stored = sessionStorage.getItem('searchResults');
      const storedQuery = sessionStorage.getItem('searchQuery');
      if (stored && storedQuery) {
        setData(JSON.parse(stored));
        setQuery(JSON.parse(storedQuery));
      }
    } catch (err) {
      console.error('Error loading search results:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleAddToWatchlist = (item: any, type: string) => {
    const watchItem = {
      id: `${item.source}-${item.operator || item.name || type}-${Date.now()}`,
      type,
      origin: query?.origin || 'Jakarta',
      destination: data?.destination || query?.destination || '',
      source: item.source || 'unknown',
      currentPrice: Number(item.price) || 0,
      initialPrice: Number(item.price) || 0,
      addedAt: new Date().toISOString(),
    };

    fetch('/api/watchlist', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(watchItem),
    })
      .then(async (res) => {
        if (res.ok) {
          setNotification(`Berhasil ditambahkan ke daftar pantau!`);
          setTimeout(() => setNotification(null), 3500);
          return;
        }
        const errJson = await res.json().catch(() => null);
        throw new Error(errJson?.error || errJson?.detail || 'Server menolak penyimpanan');
      })
      .catch((err) => {
        console.error(err);
        alert('Gagal menambahkan ke daftar pantau. Pastikan server backend berjalan.');
      });
  };

  const formatIDR = (num: number) => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      maximumFractionDigits: 0,
    }).format(num);
  };

  // Ambil ulang data (dipakai saat data tempat OSM masih dimuat di backend).
  // Ini TIDAK mengarang data: hanya memanggil ulang endpoint yang sama.
  const handleRefreshData = async () => {
    const destination = query?.destination || data?.destination;
    if (!destination) return;
    setRefreshing(true);
    try {
      const response = await fetch('/api/tickets/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin: query?.origin || data?.origin || 'Jakarta',
          destination,
          date: query?.dateFrom || data?.dateFrom,
          dateFrom: query?.dateFrom || data?.dateFrom,
          dateTo: query?.dateTo || data?.dateTo,
          transportType: query?.transportType || 'all',
        }),
      });
      const fresh = await response.json();
      if (response.ok && fresh?.success) {
        setData(fresh);
        sessionStorage.setItem('searchResults', JSON.stringify(fresh));
        setNotification('Data diperbarui.');
        setTimeout(() => setNotification(null), 3000);
      }
    } catch (err) {
      console.error('Gagal memuat ulang data:', err);
    } finally {
      setRefreshing(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-16 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-zinc-600 dark:text-zinc-400 font-medium">
            Memuat perbandingan harga & rekomendasi bergambar...
          </p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-16">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <div className="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-blue-900/40 text-blue-600 flex items-center justify-center mx-auto mb-4 text-2xl font-bold">
            🔍
          </div>
          <h1 className="text-3xl font-bold text-zinc-900 dark:text-white mb-2">
            Belum Ada Data Pencarian
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400 mb-8 max-w-md mx-auto">
            Silakan masukkan kota asal dan destinasi tujuan untuk membandingkan tiket kereta, tiket pesawat, penginapan, dan kuliner khas.
          </p>
          <button
            onClick={() => router.push('/search')}
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-8 rounded-2xl shadow-lg transition-all"
          >
            Mulai Cari Tiket
          </button>
        </div>
      </div>
    );
  }

  const destination = data.destination || query?.destination || 'Destinasi';
  const origin = data.origin || query?.origin || 'Jakarta';
  const trains = sanitizeAndValidateTrainList(data.trains || [], origin, destination);
  const flights = data.flights || [];
  const hotels = data.hotels || [];
  const hotelBookingLinks = data.hotel_booking_links || [];
  const hotelNote = data.hotel_note || null;
  const attractions = data.attractions || data.venues || [];
  const culinary = data.culinary || [];
  const comparison = data.comparison_summary || {};
  // Simulasi HANYA bila backend menandainya demikian. Ketiadaan provider live
  // adalah kondisi berbeda dan ditampilkan dengan pesan tersendiri.
  const isSimulated = data?.is_simulated === true;
  const isNoLiveProvider = !isSimulated && data?.source_verified !== true;

  // Filter transport
  const filteredTrains = transportFilter === 'flight' ? [] : trains;
  const filteredFlights = transportFilter === 'train' ? [] : flights;
  const totalTransportCount = filteredTrains.length + filteredFlights.length;

  return (
    <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Notifikasi Pop-up */}
        {notification && (
          <div className="fixed top-20 right-6 z-50 bg-emerald-600 text-white px-5 py-3 rounded-2xl shadow-2xl flex items-center gap-2 animate-bounce">
            <CheckCircle2 className="w-5 h-5" />
            <span className="font-bold text-sm">{notification}</span>
          </div>
        )}

        {/* Header Hasil Pencarian */}
        <div className="glass-card-3d rounded-3xl p-6 sm:p-7 mb-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                <span className="text-xs font-bold px-3 py-1 rounded-full bg-blue-50 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300">
                  Rute Indonesia
                </span>
                <span className="text-xs text-zinc-500">
                  {query?.dateFrom} s/d {query?.dateTo}
                </span>
              </div>
              <h1 className="text-2xl md:text-3xl font-black text-zinc-900 dark:text-white">
                {origin} <span className="text-zinc-400">→</span> {destination}
              </h1>
              <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">
                Ditemukan {trains.length} opsi kereta, {flights.length} opsi pesawat, {hotels.length} penginapan, dan {attractions.length + culinary.length} spot wisata & kuliner khas.
              </p>
            </div>

            <div className="flex gap-2">
              <button
                onClick={() => router.push('/search')}
                className="px-4 py-2.5 text-xs font-bold rounded-2xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 transition-all cursor-pointer"
              >
                Ubah Pencarian
              </button>
              <button
                onClick={() =>
                  router.push(
                    `/itinerary?destination=${encodeURIComponent(
                      destination
                    )}&dateFrom=${query?.dateFrom || ''}&dateTo=${
                      query?.dateTo || ''
                    }`
                  )
                }
                className="px-5 py-2.5 text-xs font-bold rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white shadow-lg shadow-blue-500/25 transition-all flex items-center gap-1.5 cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Buat Itinerary Bergambar</span>
              </button>
            </div>
          </div>
        </div>

        {/* BANNER SUMBER DATA */}
        {(isSimulated || isNoLiveProvider) && (
          <div className="mb-8 border border-amber-400/70 dark:border-amber-600/50 bg-amber-50 dark:bg-amber-950/30 rounded-3xl p-5 sm:p-6">
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 shrink-0 rounded-lg bg-amber-500 text-zinc-900 flex items-center justify-center">
                <AlertTriangle className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-base sm:text-lg font-black text-zinc-900 dark:text-white">
                  {isSimulated
                    ? 'Data SIMULASI — bukan penawaran nyata'
                    : 'Tidak ada provider tiket live yang aktif'}
                </h2>
                <p className="text-xs sm:text-sm text-zinc-700 dark:text-zinc-300 mt-1">
                  {data?.data_source_note ||
                    (isSimulated
                      ? 'Harga, jadwal, dan ketersediaan berasal dari katalog lokal Travel OS (simulasi), bukan dari penyedia tiket nyata.'
                      : 'Travel OS tidak menampilkan harga simulasi. Periksa harga terkini melalui tautan pencarian resmi di bawah.')}
                </p>
                <p className="text-xs text-zinc-600 dark:text-zinc-400 mt-2">
                  Sumber data halaman ini:{' '}
                  <b>{data?.data_source || 'tidak diketahui'}</b>. Travel OS tidak
                  mengarang harga — periksa harga resmi langsung di situs
                  masing-masing.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* TAUTAN PENCARIAN RESMI (dipakai saat tidak ada harga live) */}
        {isNoLiveProvider && (data?.booking_links?.length ?? 0) > 0 && (
          <div className="mb-8 bg-white/90 dark:bg-zinc-900/90 border border-zinc-200/70 dark:border-zinc-800 rounded-3xl p-5 sm:p-6 shadow-sm">
            <h2 className="text-sm font-black text-zinc-900 dark:text-white mb-3 flex items-center gap-2">
              <ExternalLink className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              Tautan pencarian resmi (tanpa klaim harga)
            </h2>
            <div className="flex flex-wrap gap-2">
              {data.booking_links.map((link: any, idx: number) => (
                <a
                  key={`${link.provider}-${idx}`}
                  href={link.booking_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-50 hover:bg-blue-100 dark:bg-blue-900/40 dark:hover:bg-blue-900/60 text-blue-700 dark:text-blue-300 transition-all"
                >
                  {link.ota || link.title || link.provider}
                  <ExternalLink className="w-3 h-3" />
                </a>
              ))}
            </div>
          </div>
        )}

        {/* STATUS DATA TEMPAT (OpenStreetMap, dimuat di latar belakang) */}
        {data?.places?.loading && (
          <div className="mb-8 bg-white/90 dark:bg-zinc-900/90 border border-blue-200/70 dark:border-blue-900/50 rounded-3xl p-5 sm:p-6 shadow-sm">
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 shrink-0 rounded-lg bg-blue-500 text-white flex items-center justify-center">
                <MapPin className="w-4 h-4" />
              </div>
              <div className="flex-1">
                <h2 className="text-sm font-black text-zinc-900 dark:text-white">
                  Data tempat wisata &amp; kuliner sedang diambil
                </h2>
                <p className="text-xs sm:text-sm text-zinc-700 dark:text-zinc-300 mt-1">
                  {data.places.note ||
                    'Server publik OpenStreetMap bisa butuh puluhan detik. Travel OS tidak menampilkan data karangan sementara menunggu.'}
                </p>
                <button
                  type="button"
                  onClick={handleRefreshData}
                  disabled={refreshing}
                  className="mt-3 inline-flex items-center gap-2 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white transition-all"
                >
                  {refreshing ? 'Memuat…' : 'Muat ulang data tempat'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* BANNER PERBANDINGAN HARGA TRANSPORTASI (HIGHLIGHT TERMURAH) */}
        {comparison && (comparison.cheapest_train || comparison.cheapest_flight) && (
          <div className="bg-gradient-to-r from-emerald-500/10 via-teal-500/10 to-blue-500/10 dark:from-emerald-950/40 dark:to-blue-950/40 border border-emerald-500/30 dark:border-emerald-800 rounded-3xl p-5 sm:p-6 mb-8 shadow-sm">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-7 h-7 rounded-lg bg-emerald-600 text-white flex items-center justify-center">
                <Tag className="w-4 h-4" />
              </div>
              <h2 className="text-base sm:text-lg font-black text-zinc-900 dark:text-white">
                {isSimulated
                  ? 'Hasil Perbandingan Tiket Termurah (Data Simulasi)'
                  : 'Hasil Perbandingan Tiket Termurah Antar Platform & Moda'}
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Opsi Kereta Api Termurah */}
              {comparison.cheapest_train && (
                <div className="bg-white/90 dark:bg-zinc-900/90 rounded-2xl p-4 border border-zinc-200/70 dark:border-zinc-800 shadow-sm">
                  <div className="flex items-center justify-between text-[11px] font-bold text-emerald-600 dark:text-emerald-400 mb-1">
                    <span className="flex items-center gap-1">
                      <Train className="w-3.5 h-3.5" />
                      <span>KERETA TERJANGKAU</span>
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-900/60">
                      {comparison.cheapest_train.source}
                    </span>
                  </div>
                  <p className="font-bold text-zinc-900 dark:text-white text-base">
                    {comparison.cheapest_train.train_name} ({comparison.cheapest_train.train_class})
                  </p>
                  <p className="text-xs text-zinc-500 mb-2">
                    Berangkat {comparison.cheapest_train.departure_time} • Durasi {comparison.cheapest_train.duration}
                  </p>
                  <p className="text-xl font-black text-emerald-600 dark:text-emerald-400">
                    {formatIDR(comparison.cheapest_train.price)}
                  </p>
                </div>
              )}

              {/* Opsi Pesawat Termurah */}
              {comparison.cheapest_flight && (
                <div className="bg-white/90 dark:bg-zinc-900/90 rounded-2xl p-4 border border-zinc-200/70 dark:border-zinc-800 shadow-sm">
                  <div className="flex items-center justify-between text-[11px] font-bold text-blue-600 dark:text-blue-400 mb-1">
                    <span className="flex items-center gap-1">
                      <Plane className="w-3.5 h-3.5" />
                      <span>PESAWAT TERJANGKAU</span>
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-blue-100 dark:bg-blue-900/60">
                      {comparison.cheapest_flight.source}
                    </span>
                  </div>
                  <p className="font-bold text-zinc-900 dark:text-white text-base">
                    {comparison.cheapest_flight.airline} ({comparison.cheapest_flight.flight_number})
                  </p>
                  <p className="text-xs text-zinc-500 mb-2">
                    Berangkat {comparison.cheapest_flight.departure_time} • Durasi {comparison.cheapest_flight.duration}
                  </p>
                  <p className="text-xl font-black text-blue-600 dark:text-blue-400">
                    {formatIDR(comparison.cheapest_flight.price)}
                  </p>
                </div>
              )}

              {/* Rekomendasi Hemat */}
              {comparison.price_difference > 0 && (
                <div className="bg-white/90 dark:bg-zinc-900/90 rounded-2xl p-4 border border-zinc-200/70 dark:border-zinc-800 shadow-sm flex flex-col justify-center">
                  <p className="text-xs font-bold text-zinc-500 dark:text-zinc-400">
                    💡 Analisis Penghematan
                  </p>
                  <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 mt-1">
                    Memilih <span className="font-bold text-emerald-600 dark:text-emerald-400">Kereta Api</span> menghemat biaya hingga:
                  </p>
                  <p className="text-2xl font-black text-emerald-600 dark:text-emerald-400 my-1">
                    {formatIDR(comparison.price_difference)}
                  </p>
                  <p className="text-[11px] text-zinc-500">
                    Bisa untuk tambahan kuliner & oleh-oleh!
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* NAVIGASI TAB KATEGORI */}
        <div className="flex flex-wrap gap-2 mb-6 border-b border-zinc-200 dark:border-zinc-800 pb-3">
          <button
            onClick={() => setActiveTab('all')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-all cursor-pointer ${
              activeTab === 'all'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            🌟 Semua Hasil
          </button>
          <button
            onClick={() => setActiveTab('transport')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-all flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'transport'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Train className="w-3.5 h-3.5" />
            <span>Tiket Transportasi</span>
            <span className="text-[11px] opacity-75">({trains.length + flights.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('hotel')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-all flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'hotel'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Building2 className="w-3.5 h-3.5" />
            <span>Penginapan & Hotel</span>
            <span className="text-[11px] opacity-75">({hotels.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('attraction')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-all flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'attraction'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Landmark className="w-3.5 h-3.5" />
            <span>Tempat Wisata</span>
            <span className="text-[11px] opacity-75">({attractions.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('culinary')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-all flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'culinary'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Utensils className="w-3.5 h-3.5" />
            <span>Kuliner Khas</span>
            <span className="text-[11px] opacity-75">({culinary.length})</span>
          </button>
        </div>

        {/* SECTION 1: TIKET TRANSPORTASI (KERETA & PESAWAT) */}
        {(activeTab === 'all' || activeTab === 'transport') && (
          <section className="mb-12">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5">
              <div>
                <h2 className="text-xl font-bold text-zinc-900 dark:text-white flex items-center gap-2">
                  <Train className="w-5 h-5 text-blue-600" />
                  <span>Perbandingan Tiket Transportasi ({totalTransportCount} Opsi)</span>
                </h2>
                <p className="text-xs text-zinc-500">
                  Harga dibandingkan langsung antar penyedia resmi (KAI Access, Tiket.com, Traveloka, AirAsia, dll.)
                </p>
              </div>

              {/* Sub Filter Transport */}
              <div className="flex items-center gap-1 bg-zinc-100 dark:bg-zinc-800 p-1 rounded-2xl text-xs font-semibold">
                <button
                  onClick={() => setTransportFilter('all')}
                  className={`px-3 py-1.5 rounded-xl transition-all cursor-pointer ${
                    transportFilter === 'all'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Semua ({trains.length + flights.length})
                </button>
                <button
                  onClick={() => setTransportFilter('train')}
                  className={`px-3 py-1.5 rounded-xl transition-all cursor-pointer ${
                    transportFilter === 'train'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Kereta ({trains.length})
                </button>
                <button
                  onClick={() => setTransportFilter('flight')}
                  className={`px-3 py-1.5 rounded-xl transition-all cursor-pointer ${
                    transportFilter === 'flight'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Pesawat ({flights.length})
                </button>
              </div>
            </div>

            {totalTransportCount > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredTrains.map((item: any, idx: number) => (
                  <PriceCard
                    key={`train-${idx}`}
                    source={item.source || 'KAI Access'}
                    itemType="train"
                    price={item.price}
                    details={item}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'train')}
                  />
                ))}

                {filteredFlights.map((item: any, idx: number) => (
                  <PriceCard
                    key={`flight-${idx}`}
                    source={item.source || 'Traveloka'}
                    itemType="flight"
                    price={item.price}
                    details={item}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'flight')}
                  />
                ))}
              </div>
            ) : (
              <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-500 text-sm">
                  {isNoLiveProvider
                    ? 'Tidak ada provider tiket live yang aktif, jadi tidak ada harga yang ditampilkan. Gunakan tautan pencarian resmi di atas untuk memeriksa harga terkini.'
                    : 'Tidak ada tiket ditemukan untuk filter ini. Coba pilih moda transportasi lain.'}
                </p>
              </div>
            )}
          </section>
        )}

        {/* SECTION 2: PENGINAPAN & HOTEL DENGAN FOTO */}
        {(activeTab === 'all' || activeTab === 'hotel') && (
          <section className="mb-12">
            <div className="mb-5">
              <h2 className="text-xl font-bold text-zinc-900 dark:text-white flex items-center gap-2">
                <Building2 className="w-5 h-5 text-blue-600" />
                <span>Rekomendasi Penginapan & Hotel di {destination}</span>
              </h2>
              <p className="text-xs text-zinc-500">
                {hotels.length > 0
                  ? 'Harga penginapan dari provider live (indikatif, bukan tarif real-time). Periksa tarif resmi di Traveloka, Tiket.com, Agoda, atau Booking.com sebelum memesan.'
                  : 'Harga kamar tidak ditampilkan. API harga hotel (Hotellook) ditutup permanen pada 20 Oktober 2025 dan tidak ada penggantinya — Travel OS tidak menampilkan harga kamar karangan. Gunakan tautan resmi di bawah untuk memeriksa tarif.'}
              </p>
            </div>

            {hotels.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {hotels.map((item: any, idx: number) => (
                  <PriceCard
                    key={`hotel-${idx}`}
                    source={item.source || 'Tiket.com'}
                    itemType="hotel"
                    price={item.price}
                    details={item}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'hotel')}
                  />
                ))}
              </div>
            ) : (
              <div className="glass-card-3d rounded-3xl p-8 border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-600 dark:text-zinc-300 text-sm font-semibold">
                  Harga hotel tidak tersedia.
                </p>
                <p className="text-zinc-500 text-xs mt-1">
                  {hotelNote ||
                    'API harga hotel (Hotellook) ditutup permanen pada 20 Oktober 2025 dan Travelpayouts tidak menyediakan API pengganti. Travel OS tidak menampilkan harga kamar karangan.'}
                </p>
                {hotelBookingLinks.length > 0 && (
                  <div className="mt-4">
                    <p className="text-[11px] font-bold text-zinc-500 dark:text-zinc-400 mb-2">
                      Cari tarif resmi penginapan (tanpa klaim harga):
                    </p>
                    <div className="flex flex-wrap gap-2 justify-center">
                      {hotelBookingLinks.map((link: any, idx: number) => (
                        <a
                          key={`hotel-link-${idx}`}
                          href={link.booking_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-50 hover:bg-blue-100 dark:bg-blue-900/40 dark:hover:bg-blue-900/60 text-blue-700 dark:text-blue-300 transition-all"
                        >
                          {link.ota || link.title || link.provider}
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        )}

        {/* SECTION 3: REKOMENDASI TEMPAT MAKAN & KULINER KHAS DENGAN FOTO */}
        {(activeTab === 'all' || activeTab === 'culinary') && (
          <section className="mb-12">
            <div className="mb-5">
              <h2 className="text-xl font-bold text-zinc-900 dark:text-white flex items-center gap-2">
                <Utensils className="w-5 h-5 text-amber-500" />
                <span>Rekomendasi Tempat Makan & Kuliner Khas {destination}</span>
              </h2>
              <p className="text-xs text-zinc-500">
                Hidangan legendaris, restoran khas, dan makanan otentik wajib coba dengan foto tempat
              </p>
            </div>

            {culinary.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {culinary.map((item: any, idx: number) => (
                  <div
                    key={`culinary-${idx}`}
                    className="glass-card-3d rounded-3xl overflow-hidden border border-zinc-200/80 dark:border-zinc-800 flex flex-col justify-between group hover:shadow-xl transition-all"
                  >
                    {/* Foto Tempat Makan */}
                    {item.image_url && (
                      <div className="relative w-full h-48 overflow-hidden">
                        {item.image_url ? (
                          <img
                            src={item.image_url}
                            alt={item.name}
                            className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
                          />
                        ) : (
                          <div className="w-full h-full bg-gradient-to-br from-zinc-200 to-zinc-300 dark:from-zinc-800 dark:to-zinc-900 flex items-center justify-center">
                            <Utensils className="w-8 h-8 text-zinc-400 dark:text-zinc-600" />
                          </div>
                        )}
                        <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/70 via-transparent to-transparent pointer-events-none" />
                        {item.rating && (
                          <div className="absolute top-3 right-3 bg-zinc-950/70 backdrop-blur-md px-2.5 py-1 rounded-xl text-xs font-bold text-amber-300 flex items-center gap-1 shadow-md">
                            <Star className="w-3.5 h-3.5 fill-amber-300 text-amber-300" />
                            <span>{item.rating}</span>
                          </div>
                        )}
                        <div className="absolute bottom-2.5 left-3 right-3 flex items-center justify-between text-white">
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-amber-500/90 backdrop-blur-md">
                            Kuliner Khas
                          </span>
                          <span className="text-xs font-bold bg-zinc-950/70 backdrop-blur-md px-2 py-0.5 rounded-md text-emerald-400">
                            {item.price_range || 'Harga belum tersedia'}
                          </span>
                        </div>
                      </div>
                    )}

                    <div className="p-5 flex-1 flex flex-col justify-between">
                      <div>
                        <h3 className="text-lg font-bold text-zinc-900 dark:text-white mb-1">
                          {item.name}
                        </h3>
                        <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-3 flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-rose-500 flex-shrink-0" />
                          <span>{item.location || destination}</span>
                        </p>
                        <div className="bg-zinc-50 dark:bg-zinc-800/60 p-3 rounded-2xl mb-3">
                          <p className="text-xs font-bold text-zinc-700 dark:text-zinc-300 mb-1 flex items-center gap-1">
                            <span>🍛 Menu Andalan:</span>
                          </p>
                          <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed">
                            {item.specialty}
                          </p>
                        </div>
                        {item.notes && (
                          <p className="text-xs text-zinc-500 italic mb-2">
                            "{item.notes}"
                          </p>
                        )}
                      </div>

                      <a
                        href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                          item.name + ' ' + destination
                        )}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mt-3 w-full py-2.5 px-3 text-xs font-bold rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 text-center transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                      >
                        <span>Lihat Lokasi di Google Maps</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-500 text-sm">
                  Belum ada data kuliner khusus untuk kota ini.
                </p>
              </div>
            )}
          </section>
        )}

        {/* SECTION 4: REKOMENDASI TEMPAT WISATA DENGAN FOTO */}
        {(activeTab === 'all' || activeTab === 'attraction') && (
          <section className="mb-12">
            <div className="mb-5">
              <h2 className="text-xl font-bold text-zinc-900 dark:text-white flex items-center gap-2">
                <Landmark className="w-5 h-5 text-emerald-600" />
                <span>Rekomendasi Tempat Wisata & Atraksi Favorit</span>
              </h2>
              <p className="text-xs text-zinc-500">
                Lengkap dengan foto objek wisata, Harga Tiket Masuk (HTM), dan jam operasional
              </p>
            </div>

            {attractions.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {attractions.map((v: any, idx: number) => (
                  <div
                    key={`venue-${idx}`}
                    className="glass-card-3d rounded-3xl overflow-hidden border border-zinc-200/80 dark:border-zinc-800 flex flex-col justify-between group hover:shadow-xl transition-all"
                  >
                    {/* Foto Tempat Wisata */}
                    {v.image_url && (
                      <div className="relative w-full h-48 overflow-hidden">
                        <img
                          src={v.image_url}
                          alt={v.name}
                          className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
                        />
                        <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/70 via-transparent to-transparent pointer-events-none" />
                        <div className="absolute top-3 left-3">
                          <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-emerald-600/90 text-white backdrop-blur-md shadow-sm">
                            {v.category || 'Wisata Populer'}
                          </span>
                        </div>
                        {v.rating && (
                          <div className="absolute top-3 right-3 bg-zinc-950/70 backdrop-blur-md px-2.5 py-1 rounded-xl text-xs font-bold text-amber-300 flex items-center gap-1 shadow-md">
                            <Star className="w-3.5 h-3.5 fill-amber-300 text-amber-300" />
                            <span>{v.rating}</span>
                          </div>
                        )}
                        <div className="absolute bottom-2.5 left-3 right-3 flex items-center justify-between text-white text-xs">
                          <span className="font-semibold text-emerald-400 bg-zinc-950/70 backdrop-blur-md px-2 py-0.5 rounded-md">
                            HTM: {v.entrance_fee || 'Belum diketahui'}
                          </span>
                          <span className="text-[11px] bg-zinc-950/70 backdrop-blur-md px-2 py-0.5 rounded-md text-zinc-300">
                            {v.operating_hours || '24 Jam'}
                          </span>
                        </div>
                      </div>
                    )}

                    <div className="p-5 flex-1 flex flex-col justify-between">
                      <div>
                        <h3 className="text-lg font-bold text-zinc-900 dark:text-white mb-1.5 leading-snug">
                          {v.name}
                        </h3>
                        <p className="text-xs text-zinc-600 dark:text-zinc-400 mb-4 leading-relaxed line-clamp-3">
                          {v.description}
                        </p>
                      </div>

                      <a
                        href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                          v.name + ' ' + destination
                        )}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="w-full py-2.5 px-3 text-xs font-bold rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 text-center transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                      >
                        <span>Lihat Lokasi di Google Maps</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-500 text-sm">
                  Tidak ada data tempat wisata ditemukan.
                </p>
              </div>
            )}
          </section>
        )}

        {/* BOTTOM ACTIONS */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center items-center mt-12 pt-8 border-t border-zinc-200 dark:border-zinc-800">
          <button
            onClick={() => router.push('/search')}
            className="w-full sm:w-auto bg-white dark:bg-zinc-900 hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-900 dark:text-white font-bold py-3.5 px-8 rounded-2xl border border-zinc-200 dark:border-zinc-800 transition-all cursor-pointer shadow-sm"
          >
            ← Cari Rute & Destinasi Lain
          </button>
          <button
            onClick={() =>
              router.push(
                `/itinerary?destination=${encodeURIComponent(
                  destination
                )}&dateFrom=${query?.dateFrom || ''}&dateTo=${
                  query?.dateTo || ''
                }`
              )
            }
            className="w-full sm:w-auto btn-3d-primary bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-bold py-3.5 px-8 rounded-2xl shadow-xl shadow-blue-500/25 transition-all flex items-center justify-center gap-2 cursor-pointer"
          >
            <Sparkles className="w-4 h-4 text-amber-300" />
            <span>Susun Itinerary AI Bergambar</span>
          </button>
        </div>
      </div>
    </div>
  );
}