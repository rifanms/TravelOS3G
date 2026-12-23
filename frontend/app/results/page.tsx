'use client';

import ResultPhoto from '../components/ResultPhoto';
import { photoKey, placePhotoSelector } from '../lib/result-photos';
import BookingLink from '../components/BookingLink';
import { PublishedBaseTariffs, PublishedFares, PublishedHotels } from '../components/PublishedRates';
import { hasPublishedRailClasses, publishedBaseTariffs, publishedFares, publishedHotels, publishedRoutesFor } from '../data/published-rates';
import { guidePlacesFor } from '../data/guide-places';
import { compareTickets, ticketPlatform } from '../lib/ticket-comparison';

import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import PriceCard from '../components/PriceCard';
import TravelLoading, { type TravelMode } from '../components/TravelLoading';
import {
  Train,
  Plane,
  Building2,
  Utensils,
  Landmark,
  MapPin,
  Clock,
  ExternalLink,
  Sparkles,
  ArrowRight,
  Filter,
  CheckCircle2,
} from 'lucide-react';
import { sanitizeAndValidateTrainList } from '../lib/trainValidator';

export default function ResultsPage() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [query, setQuery] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'all' | 'transport' | 'hotel' | 'attraction' | 'culinary'>('all');
  const [transportFilter, setTransportFilter] = useState<TravelMode>('all');
  const [notification, setNotification] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [expandedLodging, setExpandedLodging] = useState(false);
  const [expandedCulinary, setExpandedCulinary] = useState(false);
  const [expandedAttractions, setExpandedAttractions] = useState(false);

  useEffect(() => {
    try {
      const stored = sessionStorage.getItem('searchResults');
      const storedQuery = sessionStorage.getItem('searchQuery');
      if (stored && storedQuery) {
        setData(JSON.parse(stored));
        const parameters = JSON.parse(storedQuery);
        setQuery(parameters);
        if (['train', 'flight', 'ship'].includes(parameters?.transportType)) {
          setTransportFilter(parameters.transportType);
        }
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

  // Muat ulang otomatis (maks. 2 kali) saat backend masih mengambil data
  // tempat OSM, supaya pengguna tidak perlu menekan tombol manual.
  const autoRefreshAttempts = useRef(0);
  useEffect(() => {
    if (loading) return;
    if (!data?.places?.loading) {
      autoRefreshAttempts.current = 0;
      return;
    }
    if (autoRefreshAttempts.current >= 2) return;
    const timer = setTimeout(() => {
      autoRefreshAttempts.current += 1;
      handleRefreshData();
    }, 2500);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, loading]);

  if (loading) {
    return (
      <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-16 px-4 flex items-center justify-center">
        <TravelLoading
          mode={(query?.transportType as TravelMode) || 'all'}
          variant="card"
          className="max-w-md"
          label="Menyiapkan hasil pencarian..."
          detail="Memuat perbandingan tiket kereta & pesawat serta rekomendasi tempat."
        />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-16">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <div className="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-blue-900/40 text-blue-600 flex items-center justify-center mx-auto mb-4 text-2xl font-bold">
            Cari
          </div>
          <h1 className="text-3xl font-bold text-zinc-900 dark:text-white mb-2">
            Belum Ada Data Pencarian
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400 mb-8 max-w-md mx-auto">
            Silakan masukkan kota asal dan destinasi tujuan untuk membandingkan tiket kereta, tiket pesawat, penginapan, dan kuliner khas.
          </p>
          <button
            onClick={() => router.push('/search')}
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-8 rounded-2xl shadow-lg transition-colors"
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
  // Tempat dari Panduan 71 rute 45 tujuan ditampilkan bersama tempat OSM,
  // tanpa duplikat nama.
  const guidePlaces = guidePlacesFor(destination);
  const mergeGuide = (places: any[], category: 'attraction' | 'culinary') => {
    const seen = new Set(places.map((place: any) => (place.name || '').trim().toLowerCase()));
    const extra = guidePlaces
      .filter((place) => place.category === category && !seen.has(place.name.trim().toLowerCase()))
      .map((place) => ({
        name: place.name,
        description: place.kind,
        ...(category === 'culinary' ? { specialty: place.kind } : {}),
        location: place.address,
        maps_url: place.mapsUrl,
        category: category === 'culinary' ? 'Kuliner' : 'Wisata',
        provider: 'panduan_71_rute',
        data_source: 'panduan_71_rute',
      }));
    return [...places, ...extra];
  };
  const attractions = mergeGuide(data.attractions || data.venues || [], 'attraction');
  const culinary = mergeGuide(data.culinary || [], 'culinary');
  const lodging = data.lodging || [];
  const placePhoto = placePhotoSelector([...lodging, ...culinary, ...attractions, ...hotels]);
  // Default hanya tampilkan kartu yang benar-benar punya foto; sisanya di balik
  // tombol "Lihat semua" supaya tidak ada kartu kosong berserakan.
  const withPhoto = (places: any[]) => places.filter((place) => Boolean(placePhoto(place)));
  const culinaryWithPhoto = withPhoto(culinary);
  const attractionsWithPhoto = withPhoto(attractions);
  const lodgingWithPhoto = withPhoto(lodging);
  const visibleCulinary = expandedCulinary ? culinary : culinaryWithPhoto;
  const visibleAttractions = expandedAttractions ? attractions : attractionsWithPhoto;
  const visibleLodging = expandedLodging ? lodging : lodgingWithPhoto;
  const references = publishedFares(origin, destination);
  const baseTariffs = publishedBaseTariffs(origin, destination);
  const routeSources = publishedRoutesFor(origin, destination);
  const hotelReferences = publishedHotels(destination);
  const referenceCounts = {
    train: references.filter((fare) => fare.mode === 'train').length,
    flight: references.filter((fare) => fare.mode === 'flight').length,
    ship: references.filter((fare) => fare.mode === 'ship').length,
  };
  const visibleReferences = references.filter((fare) => transportFilter === 'all' || fare.mode === transportFilter);

  // Filter transport
  const filteredTrains = transportFilter === 'flight' || transportFilter === 'ship' ? [] : [...trains].sort((a, b) => Number(a.price) - Number(b.price));
  const filteredFlights = transportFilter === 'train' || transportFilter === 'ship' ? [] : [...flights].sort((a, b) => Number(a.price) - Number(b.price));
  const totalTransportCount = filteredTrains.length + filteredFlights.length;
  const ticketPhotoCandidates = [...filteredTrains, ...filteredFlights].map((ticket) => ({
    name: [ticket.train_number || ticket.train_name, ticket.flight_number, ticket.airline].filter(Boolean).join(' '),
    image_url: ticket.image_url as string | undefined,
  }));
  const ticketPhoto = placePhotoSelector(ticketPhotoCandidates);
  const shownTicketPhotos = new Set<string>();
  const distinctTicketPhoto = (index: number) => {
    const source = ticketPhoto(ticketPhotoCandidates[index]);
    const key = photoKey(source);
    if (!key || shownTicketPhotos.has(key)) return undefined;
    shownTicketPhotos.add(key);
    return source;
  };
  const ticketModes = [
    { mode: 'train', label: 'Kereta', offers: filteredTrains },
    { mode: 'flight', label: 'Pesawat', offers: filteredFlights },
  ] as const;
  const departureFrom = query?.dateFrom || data.dateFrom || data.date;
  const departureTo = query?.dateTo || data.dateTo;

  return (
    <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Notifikasi Pop-up */}
        {notification && (
          <div className="fixed top-20 right-6 z-50 bg-emerald-600 text-white px-5 py-3 rounded-2xl shadow-2xl flex items-center gap-2">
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
                Ada {trains.length + flights.length} penawaran tiket, {references.length} referensi tarif, serta rekomendasi di kota tujuan.
                {data.is_simulated === true && ' Data simulasi.'}
              </p>
            </div>

            <div className="flex gap-2">
              <button
                onClick={() => router.push('/search')}
                className="px-4 py-2.5 text-xs font-bold rounded-2xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 transition-colors cursor-pointer"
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
                className="bg-blue-700 px-5 py-2.5 text-xs font-bold rounded-2xl text-white shadow-lg shadow-blue-500/25 transition-colors flex items-center gap-1.5 cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Buat Itinerary Bergambar</span>
              </button>
            </div>
          </div>
        </div>

        {/* TAUTAN PENCARIAN RESMI (dipakai saat tidak ada harga live) */}
        {(data?.booking_links?.length ?? 0) > 0 && (
          <div className="mb-8 bg-white/90 dark:bg-zinc-900/90 border border-zinc-200/70 dark:border-zinc-800 rounded-3xl p-5 sm:p-6 shadow-sm">
            <h2 className="text-sm font-black text-zinc-900 dark:text-white mb-3 flex items-center gap-2">
              <ExternalLink className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              Cek tiket di platform
            </h2>
            <div className="flex flex-wrap gap-2">
              {data.booking_links.map((link: any, idx: number) => (
                <BookingLink mode={link.transport_category === 'kereta' ? 'train' : link.transport_category === 'pesawat' ? 'flight' : (query?.transportType as TravelMode) || 'all'}
                  key={`${link.provider}-${idx}`}
                  href={link.booking_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-50 hover:bg-blue-100 dark:bg-blue-900/40 dark:hover:bg-blue-900/60 text-blue-700 dark:text-blue-300 transition-colors"
                >
                  {link.ota || link.title || link.provider}
                  <ExternalLink className="w-3 h-3" />
                </BookingLink>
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
                  className="mt-3 inline-flex items-center gap-2 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white transition-colors"
                >
                  {refreshing ? (
                    <TravelLoading
                      mode="all"
                      variant="inline"
                      label="Memuat…"
                      className="text-white"
                    />
                  ) : (
                    'Muat ulang data tempat'
                  )}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* NAVIGASI TAB KATEGORI */}
        <div className="flex flex-wrap gap-2 mb-6 border-b border-zinc-200 dark:border-zinc-800 pb-3">
          <button
            onClick={() => setActiveTab('all')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-colors cursor-pointer ${
              activeTab === 'all'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            Semua Hasil
          </button>
          <button
            onClick={() => setActiveTab('transport')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-colors flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'transport'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Train className="w-3.5 h-3.5" />
            <span>Tiket Transportasi</span>
            <span className="text-[11px] opacity-75">({trains.length + flights.length + references.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('hotel')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-colors flex items-center gap-1.5 cursor-pointer ${
              activeTab === 'hotel'
                ? 'bg-blue-600 text-white shadow-md'
                : 'bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 border border-zinc-200/60 dark:border-zinc-800'
            }`}
          >
            <Building2 className="w-3.5 h-3.5" />
            <span>Penginapan & Hotel</span>
            <span className="text-[11px] opacity-75">({hotels.length + lodging.length + hotelReferences.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('attraction')}
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-colors flex items-center gap-1.5 cursor-pointer ${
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
            className={`px-4 py-2 text-xs font-bold rounded-2xl transition-colors flex items-center gap-1.5 cursor-pointer ${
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
                  <span>Perbandingan Tiket Transportasi</span>
                </h2>
                <p className="text-xs text-zinc-500">
                  Harga dikelompokkan per moda dan jenis tarif pada tanggal yang dipilih.
                </p>
              </div>

              {/* Sub Filter Transport */}
              <div className="flex flex-wrap items-center gap-1 bg-zinc-100 dark:bg-zinc-800 p-1 rounded-2xl text-xs font-semibold">
                <button
                  onClick={() => setTransportFilter('all')}
                  className={`px-3 py-1.5 rounded-xl transition-colors cursor-pointer ${
                    transportFilter === 'all'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Semua ({trains.length + flights.length + references.length})
                </button>
                <button
                  onClick={() => setTransportFilter('train')}
                  className={`px-3 py-1.5 rounded-xl transition-colors cursor-pointer ${
                    transportFilter === 'train'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Kereta ({trains.length + referenceCounts.train})
                </button>
                <button
                  onClick={() => setTransportFilter('flight')}
                  className={`px-3 py-1.5 rounded-xl transition-colors cursor-pointer ${
                    transportFilter === 'flight'
                      ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm'
                      : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-white'
                  }`}
                >
                  Pesawat ({flights.length + referenceCounts.flight})
                </button>
                <button
                  onClick={() => setTransportFilter('ship')}
                  className={transportFilter === 'ship'
                    ? 'rounded-xl bg-white px-3 py-1.5 text-blue-700 shadow-sm dark:bg-zinc-900 dark:text-blue-300'
                    : 'rounded-xl px-3 py-1.5 text-zinc-600 dark:text-zinc-300'}
                >
                  Kapal ({referenceCounts.ship})
                </button>
              </div>
            </div>

            {ticketModes.map(({ mode, label, offers }) =>
              compareTickets(offers, mode, departureFrom, departureTo).map((group) => (
                <section key={mode + group.confidence} className="glass-card-3d mb-6 rounded-2xl p-5">
                  <h3 className="font-bold">{label} · {group.confidence === 'live' ? 'Harga langsung' : 'Harga indikatif'}</h3>
                  <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">
                    {group.platforms.length > 1
                      ? 'Ringkasan harga terendah yang tersedia dari setiap platform.'
                      : 'Harga dari beberapa platform belum tersedia untuk tanggal ini.'}
                  </p>
                  <dl className="mt-4 grid gap-3 sm:grid-cols-3">
                    {group.tiers.map(({ label: tier, offer }) => offer && (
                      <div key={tier} className="border-t border-zinc-200 pt-2 dark:border-zinc-700">
                        <dt className="text-sm">{tier}</dt>
                        <dd className="font-bold tabular-nums">{formatIDR(Number(offer.price))}</dd>
                        <dd className="text-sm">{ticketPlatform(offer)}</dd>
                      </div>
                    ))}
                  </dl>
                  {group.platforms.length > 1 && (
                    <details className="mt-4">
                      <summary className="cursor-pointer text-sm font-semibold">Lihat semua platform</summary>
                      <ul className="mt-2 divide-y divide-zinc-200 dark:divide-zinc-700">
                        {group.platforms.map((offer) => (
                          <li key={ticketPlatform(offer)} className="flex justify-between gap-3 py-2 text-sm">
                            <span>{ticketPlatform(offer)}</span>
                            <span className="shrink-0 tabular-nums">{formatIDR(Number(offer.price))}</span>
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                  {group.sameTrips.map((trip, index) => (
                    <details key={index} className="mt-4">
                      <summary className="cursor-pointer text-sm font-semibold">
                        {trip[0].train_name || trip[0].flight_number} · {trip[0].departure_date}, {trip[0].departure_time}
                      </summary>
                      <ul className="mt-2 divide-y divide-zinc-200 dark:divide-zinc-700">
                        {trip.map((offer) => (
                          <li key={ticketPlatform(offer)} className="flex justify-between gap-3 py-2 text-sm">
                            <span>{ticketPlatform(offer)}</span>
                            <span className="shrink-0 tabular-nums">{formatIDR(Number(offer.price))}</span>
                          </li>
                        ))}
                      </ul>
                    </details>
                  ))}
                </section>
              )),
            )}

            {(transportFilter === 'all' || transportFilter === 'train') &&
              hasPublishedRailClasses(origin, destination) && (
                <section className="glass-card-3d mb-6 rounded-2xl p-5" aria-label="Kelas kereta di rute ini">
                  <h3 className="font-bold">Kelas kereta Jakarta–Yogyakarta</h3>
                  <ul className="mt-3 flex flex-wrap gap-2">
                    {['Ekonomi', 'Eksekutif', 'Priority', 'Imperial', 'Luxury', 'Sleeper', 'Compartment'].map((fareClass) => (
                      <li key={fareClass} className="rounded-lg bg-zinc-100 px-3 py-1.5 text-sm dark:bg-zinc-800">{fareClass}</li>
                    ))}
                  </ul>
                  <a href="https://www.tiket.com/id-id/kereta-api/rute/jakarta-ke-yogyakarta" target="_blank" rel="noopener noreferrer" className="mt-3 inline-block text-sm font-semibold text-blue-700 dark:text-blue-300">
                    Cek jadwal dan kelas di tiket.com
                  </a>
                </section>
              )}
            <PublishedFares fares={visibleReferences} />
            {(transportFilter === 'all' || transportFilter === 'ship') && (
              <PublishedBaseTariffs tariffs={baseTariffs} />
            )}
            {visibleReferences.length === 0 && routeSources
              .filter((route) => transportFilter === 'all' || route.mode === transportFilter)
              .map((route) => (
                <div key={`${route.mode}-${route.origin}-${route.destination}`} className="mb-5 flex flex-wrap items-center gap-3 text-sm">
                  <a href={route.url} target="_blank" rel="noopener noreferrer" className="font-semibold text-blue-700 dark:text-blue-300">
                    Lihat informasi rute {route.origin} → {route.destination}
                  </a>
                  {route.mode === 'ship' && (
                    <BookingLink mode="ship" href="https://trip.ferizy.com/" target="_blank" rel="noopener noreferrer" className="font-semibold text-blue-700 dark:text-blue-300">
                      Cek di Ferizy
                    </BookingLink>
                  )}
                </div>
              ))}

            {totalTransportCount > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredTrains.map((item: any, idx: number) => (
                  <PriceCard
                    key={`train-${idx}`}
                    source={ticketPlatform(item)}
                    itemType="train"
                    price={item.price}
                    details={{ ...item, image_url: distinctTicketPhoto(idx) }}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'train')}
                  />
                ))}

                {filteredFlights.map((item: any, idx: number) => (
                  <PriceCard
                    key={`flight-${idx}`}
                    source={ticketPlatform(item)}
                    itemType="flight"
                    price={item.price}
                    details={{ ...item, image_url: distinctTicketPhoto(filteredTrains.length + idx) }}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'flight')}
                  />
                ))}
              </div>
            ) : visibleReferences.length === 0 && (
              <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-500 text-sm">
                  Belum ada tarif untuk rute dan moda ini. Coba tanggal lain atau cek di platform.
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
                  : 'Lokasi penginapan bersumber dari OpenStreetMap. Periksa tarif kamar dan ketersediaan di situs penyedia.'}
              </p>
            </div>

            <PublishedHotels hotels={hotelReferences} />

            {lodging.length > 0 && (
              <div className="mb-5">
              {visibleLodging.length > 0 && (
              <ul className="grid gap-4 md:grid-cols-2 lg:grid-cols-3" id="lodging-results">
                {(expandedLodging ? visibleLodging : visibleLodging.slice(0, 12)).map((place: { place_key: string; name: string; location?: string; coordinates?: string; description?: string; image_url?: string | null }) => (
                  <li key={place.place_key} className="glass-card-3d rounded-2xl p-4">
                    <ResultPhoto kind="hotel" name={place.name} source={placePhoto(place)} className="mb-3" />
                    <h3 className="font-semibold">{place.name}</h3>
                    <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">{place.location || destination}</p>
                    {place.description && <p className="mt-1 text-sm">{place.description}</p>}
                    <a
                      href={'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(place.coordinates || (place.name + ' ' + destination))}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-blue-700 dark:text-blue-300"
                    >
                      <MapPin className="h-4 w-4" /> Buka peta
                    </a>
                  </li>
                ))}
              </ul>
              )}
              {visibleLodging.length === 0 && (
                <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                  <p className="text-zinc-500 text-sm">
                    Belum ada foto yang benar-benar cocok untuk penginapan di kota ini.
                  </p>
                </div>
              )}
              {(lodging.length > 12 || lodgingWithPhoto.length < lodging.length) && (
                <button
                  type="button"
                  aria-expanded={expandedLodging}
                  aria-controls="lodging-results"
                  onClick={() => setExpandedLodging((expanded) => !expanded)}
                  className="mt-3 min-h-10 rounded-lg px-3 text-sm font-semibold text-blue-700 dark:text-blue-300"
                >
                  {expandedLodging
                    ? 'Tampilkan hanya penginapan berfoto'
                    : 'Lihat semua ' + lodging.length + ' penginapan (termasuk yang belum berfoto)'}
                </button>
              )}
              </div>
            )}

            {hotels.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {hotels.map((item: any, idx: number) => (
                  <PriceCard
                    key={`hotel-${idx}`}
                    source={ticketPlatform(item)}
                    itemType="hotel"
                    price={item.price}
                    details={{ ...item, image_url: placePhoto(item) }}
                    onAddToWatchlist={() => handleAddToWatchlist(item, 'hotel')}
                  />
                ))}
              </div>
            ) : (
              <div className="glass-card-3d rounded-3xl p-8 border border-zinc-200 dark:border-zinc-800">
                <p className="text-zinc-600 dark:text-zinc-300 text-sm font-semibold">
                  {hotelReferences.length ? 'Cek ketersediaan kamar untuk tanggal Anda' : 'Harga hotel tidak tersedia.'}
                </p>
                <p className="text-zinc-500 text-xs mt-1">
                  {hotelReferences.length ? 'Tautan berikut membantu mencari lebih banyak pilihan di kota ini.' : hotelNote ||
                    'API harga hotel (Hotellook) ditutup permanen pada 20 Oktober 2025 dan Travelpayouts tidak menyediakan API pengganti. Travel OS tidak menampilkan harga kamar karangan.'}
                </p>
                {hotelBookingLinks.length > 0 && (
                  <div className="mt-4">
                    <p className="text-[11px] font-bold text-zinc-500 dark:text-zinc-400 mb-2">
                      Cari tarif resmi penginapan (tanpa klaim harga):
                    </p>
                    <div className="flex flex-wrap gap-2 justify-center">
                      {hotelBookingLinks.map((link: any, idx: number) => (
                        <BookingLink mode={'hotel'}
                          key={`hotel-link-${idx}`}
                          href={link.booking_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl text-xs font-bold bg-blue-50 hover:bg-blue-100 dark:bg-blue-900/40 dark:hover:bg-blue-900/60 text-blue-700 dark:text-blue-300 transition-colors"
                        >
                          {link.ota || link.title || link.provider}
                          <ExternalLink className="w-3 h-3" />
                        </BookingLink>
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
              <>
              {visibleCulinary.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" id="culinary-results">
                {visibleCulinary.map((item: any, idx: number) => (
                  <div
                    key={`culinary-${idx}`}
                    className="glass-card-3d rounded-3xl overflow-hidden border border-zinc-200/80 dark:border-zinc-800 flex flex-col justify-between group hover:shadow-xl transition-colors"
                  >
                    <ResultPhoto kind="culinary" name={item.name} source={placePhoto(item)} className="px-4 pt-4" />

                    <div className="p-5 flex-1 flex flex-col justify-between">
                      <div>
                        <h3 className="text-lg font-bold text-zinc-900 dark:text-white mb-1">
                          {item.name}
                        </h3>
                        {item.rating && <p className="text-sm">Rating {item.rating}</p>}
                        {item.price_range && <p className="text-sm">{item.price_range}</p>}
                        <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-3 flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-rose-500 flex-shrink-0" />
                          <span>{item.location || destination}</span>
                        </p>
                        <div className="bg-zinc-50 dark:bg-zinc-800/60 p-3 rounded-2xl mb-3">
                          <p className="text-xs font-bold text-zinc-700 dark:text-zinc-300 mb-1 flex items-center gap-1">
                            <span>Menu Andalan:</span>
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
                        href={item.maps_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                          item.name + ' ' + destination
                        )}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mt-3 w-full py-2.5 px-3 text-xs font-bold rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 text-center transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
                      >
                        <span>Lihat Lokasi di Google Maps</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
              )}
              {visibleCulinary.length === 0 && (
                <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                  <p className="text-zinc-500 text-sm">
                    Belum ada foto yang benar-benar cocok untuk tempat makan di kota ini.
                  </p>
                </div>
              )}
              {(culinaryWithPhoto.length < culinary.length) && (
                <button
                  type="button"
                  aria-expanded={expandedCulinary}
                  aria-controls="culinary-results"
                  onClick={() => setExpandedCulinary((expanded) => !expanded)}
                  className="mt-3 min-h-10 rounded-lg px-3 text-sm font-semibold text-blue-700 dark:text-blue-300"
                >
                  {expandedCulinary
                    ? 'Tampilkan hanya tempat makan berfoto'
                    : 'Lihat semua ' + culinary.length + ' tempat makan (termasuk yang belum berfoto)'}
                </button>
              )}
              </>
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
              <>
              {visibleAttractions.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" id="attraction-results">
                {visibleAttractions.map((v: any, idx: number) => (
                  <div
                    key={`venue-${idx}`}
                    className="glass-card-3d rounded-3xl overflow-hidden border border-zinc-200/80 dark:border-zinc-800 flex flex-col justify-between group hover:shadow-xl transition-colors"
                  >
                    <ResultPhoto kind="attraction" name={v.name} source={placePhoto(v)} className="px-4 pt-4" />

                    <div className="p-5 flex-1 flex flex-col justify-between">
                      <div>
                        <h3 className="text-lg font-bold text-zinc-900 dark:text-white mb-1.5 leading-snug">
                          {v.name}
                        </h3>
                        {v.rating && <p className="text-sm">Rating {v.rating}</p>}
                        {v.entrance_fee && <p className="text-sm">HTM {v.entrance_fee}</p>}
                        {v.operating_hours && <p className="text-sm">{v.operating_hours}</p>}
                        <p className="text-xs text-zinc-600 dark:text-zinc-400 mb-4 leading-relaxed line-clamp-3">
                          {v.description}
                        </p>
                      </div>

                      <a
                        href={v.maps_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                          v.name + ' ' + destination
                        )}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="w-full py-2.5 px-3 text-xs font-bold rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 text-center transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
                      >
                        <span>Lihat Lokasi di Google Maps</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
              )}
              {visibleAttractions.length === 0 && (
                <div className="glass-card-3d rounded-3xl p-8 text-center border border-zinc-200 dark:border-zinc-800">
                  <p className="text-zinc-500 text-sm">
                    Belum ada foto yang benar-benar cocok untuk tempat wisata di kota ini.
                  </p>
                </div>
              )}
              {(attractionsWithPhoto.length < attractions.length) && (
                <button
                  type="button"
                  aria-expanded={expandedAttractions}
                  aria-controls="attraction-results"
                  onClick={() => setExpandedAttractions((expanded) => !expanded)}
                  className="mt-3 min-h-10 rounded-lg px-3 text-sm font-semibold text-blue-700 dark:text-blue-300"
                >
                  {expandedAttractions
                    ? 'Tampilkan hanya tempat wisata berfoto'
                    : 'Lihat semua ' + attractions.length + ' tempat wisata (termasuk yang belum berfoto)'}
                </button>
              )}
              </>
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
            className="w-full sm:w-auto bg-white dark:bg-zinc-900 hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-900 dark:text-white font-bold py-3.5 px-8 rounded-2xl border border-zinc-200 dark:border-zinc-800 transition-colors cursor-pointer shadow-sm"
          >
            Cari rute lain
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
            className="bg-blue-700 w-full sm:w-auto btn-3d-primary text-white font-bold py-3.5 px-8 rounded-2xl shadow-xl shadow-blue-500/25 transition-colors flex items-center justify-center gap-2 cursor-pointer"
          >
            <Sparkles className="w-4 h-4 text-amber-300" />
            <span>Susun itinerary</span>
          </button>
        </div>
      </div>
    </div>
  );
}