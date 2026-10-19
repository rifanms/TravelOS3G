'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import DatePicker from '../components/DatePicker';
import {
  MapPin,
  Calendar,
  Sparkles,
  Clock,
  Wallet,
  Compass,
  ArrowRight,
  ExternalLink,
  Star,
  Copy,
  Check,
  Camera,
  Navigation,
  FileText,
  LayoutGrid,
  Utensils,
  Building2,
  Tag,
  Info,
} from 'lucide-react';

function ItineraryForm() {
  const searchParams = useSearchParams();

  // Tanggal default: Besok & +3 hari
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  const next3Days = new Date(today);
  next3Days.setDate(today.getDate() + 4);

  const defaultDateFrom = tomorrow.toISOString().split('T')[0];
  const defaultDateTo = next3Days.toISOString().split('T')[0];

  const [formData, setFormData] = useState({
    destination: searchParams.get('destination') || 'Yogyakarta',
    dateFrom: searchParams.get('dateFrom') || defaultDateFrom,
    dateTo: searchParams.get('dateTo') || defaultDateTo,
    budget: '',
    preferences: '',
  });

  const [itinerary, setItinerary] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [viewMode, setViewMode] = useState<'visual' | 'text'>('visual');

  useEffect(() => {
    const dest = searchParams.get('destination');
    const from = searchParams.get('dateFrom');
    const to = searchParams.get('dateTo');

    if (dest || from || to) {
      setFormData((prev) => ({
        ...prev,
        destination: dest || prev.destination,
        dateFrom: from || prev.dateFrom,
        dateTo: to || prev.dateTo,
      }));
    }
  }, [searchParams]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('/api/itinerary/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          destination: formData.destination,
          dateFrom: formData.dateFrom,
          dateTo: formData.dateTo,
          budget: formData.budget ? `Rp ${formData.budget}` : undefined,
          preferences: formData.preferences || undefined,
        }),
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => null);
        const detail = errJson?.detail;
        setError(
          Array.isArray(detail)
            ? detail
                .map((d: any) => d?.msg || JSON.stringify(d))
                .join('; ')
            : detail || errJson?.error || 'Gagal menghasilkan itinerary. Coba lagi.'
        );
        return;
      }

      const data = await response.json();
      if (data.success) {
        setItinerary({
          destination: data.destination || formData.destination,
          dateFrom: data.dateFrom || formData.dateFrom,
          dateTo: data.dateTo || formData.dateTo,
          content: data.itinerary || '',
          model: data.metadata?.model,
          hotels: data.hotels || [],
          attractions: data.attractions || [],
          culinary: data.culinary || [],
          days: data.days || [],
          // Provenance jujur dari backend (Fase 3).
          itinerarySource: data.itinerary_source,
          aiModel: data.ai_model,
          note: data.note,
          placesSource: data.places_source,
          sourceVerified: data.source_verified === true,
          placesLoading: data.places_loading === true,
          // Tempat yang dilewatkan karena di luar jam buka OSM (jujur, tidak disembunyikan).
          unscheduledPlaces: data.unscheduled_places || [],
          scheduling: data.metadata?.scheduling || null,
        });
        setViewMode('visual'); // Default to visual with photos!
      } else {
        setError(
          data.note || data.error || 'Gagal menghasilkan itinerary yang valid.'
        );
      }
    } catch (err: any) {
      setError(
        'Gagal terhubung ke layanan itinerary. Pastikan server backend sedang aktif.'
      );
      console.error('Itinerary generation error:', err);
    } finally {
      setLoading(false);
    }
  };

  const setSampleDestination = (dest: string) => {
    setFormData((prev) => ({
      ...prev,
      destination: dest,
    }));
  };

  const addPreference = (pref: string) => {
    setFormData((prev) => {
      const current = prev.preferences
        ? prev.preferences.split(',').map((s) => s.trim())
        : [];
      if (current.includes(pref)) {
        return {
          ...prev,
          preferences: current.filter((p) => p !== pref).join(', '),
        };
      }
      return {
        ...prev,
        preferences: current.length ? `${prev.preferences}, ${pref}` : pref,
      };
    });
  };

  const handleCopy = () => {
    if (!itinerary?.content) return;
    navigator.clipboard.writeText(itinerary.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatIDR = (num: number) => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      maximumFractionDigits: 0,
    }).format(num);
  };

  return (
    <div className="relative bg-zinc-50 dark:bg-zinc-950 min-h-screen py-6 md:py-10 overflow-hidden">
      {/* 3D Ambient Lighting Glow */}
      <div className="absolute top-12 left-1/4 w-96 h-96 bg-blue-400/10 dark:bg-blue-600/10 rounded-full blur-3xl pointer-events-none animate-pulse-glow" />
      <div className="absolute top-48 right-1/4 w-96 h-96 bg-indigo-400/10 dark:bg-indigo-600/10 rounded-full blur-3xl pointer-events-none animate-pulse-glow" />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* HEADER SECTION WITH 3D BOT ACCENT */}
        <div className="text-center mb-6 sm:mb-8">
          <div className="inline-flex items-center gap-2.5 px-3.5 py-1 rounded-full bg-white/80 dark:bg-zinc-900/80 backdrop-blur-md border border-zinc-200/80 dark:border-zinc-700/80 shadow-md shadow-blue-500/10 text-xs font-semibold mb-3">
            <div className="relative w-5 h-5 rounded-full overflow-hidden shadow-inner flex-shrink-0">
              <img
                src="/images/bot-3d.jpg"
                alt="3D AI Bot"
                className="w-full h-full object-cover"
              />
            </div>
            <span className="bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent font-bold">
              Travel OS 3D Visual Planner
            </span>
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          </div>

          <h1 className="text-2xl sm:text-4xl font-black text-zinc-900 dark:text-white tracking-tight leading-tight">
            Generator Itinerary Liburan <span className="text-blue-600 dark:text-blue-400">Bergambar 3D</span>
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400 text-xs sm:text-sm mt-1.5 max-w-xl mx-auto leading-relaxed">
            Menyusun jadwal harian otomatis dari <b>tempat wisata & kuliner nyata di OpenStreetMap</b>. Narasi oleh Ollama (RAG ketat); Travel OS tidak mengarang tempat atau harga.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Form Input (3D Glass Card) */}
          <div className="lg:col-span-4">
            <form
              onSubmit={handleGenerate}
              className="glass-card-3d rounded-3xl p-6 space-y-5 transform-style-3d transition-all"
            >
              <div className="flex items-center justify-between pb-3 border-b border-zinc-100 dark:border-zinc-800">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white flex items-center justify-center shadow-lg shadow-blue-500/25">
                    <Compass className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-zinc-900 dark:text-white">
                      Detail Rencana Liburan
                    </h2>
                    <p className="text-[11px] text-zinc-500">Sesuaikan jadwal & preferensi</p>
                  </div>
                </div>
              </div>

              {/* Kota / Destinasi */}
              <div>
                <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1 flex items-center justify-between">
                  <span>Kota / Destinasi Tujuan</span>
                  <span className="text-[10px] text-zinc-400 font-normal">Indonesia</span>
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-zinc-400">
                    <MapPin className="w-4 h-4 text-blue-600" />
                  </div>
                  <input
                    type="text"
                    value={formData.destination}
                    onChange={(e) =>
                      setFormData({ ...formData, destination: e.target.value })
                    }
                    className="w-full pl-10 pr-3.5 py-2.5 border border-zinc-300 dark:border-zinc-700 rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none transition-all shadow-sm"
                    placeholder="Contoh: Yogyakarta, Bali, Bandung"
                    required
                  />
                </div>

                {/* Destinasi Populer Chips */}
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {['Yogyakarta', 'Bali', 'Bandung', 'Surabaya', 'Malang'].map((city) => (
                    <button
                      key={city}
                      type="button"
                      onClick={() => setSampleDestination(city)}
                      className={`text-[11px] px-2.5 py-1 rounded-lg transition-all cursor-pointer ${
                        formData.destination.toLowerCase() === city.toLowerCase()
                          ? 'bg-blue-600 text-white shadow-sm font-semibold'
                          : 'bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300'
                      }`}
                    >
                      {city}
                    </button>
                  ))}
                </div>
              </div>

              {/* Tanggal Mulai & Selesai */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <DatePicker
                  label="Tanggal Mulai"
                  value={formData.dateFrom}
                  onChange={(date) => setFormData({ ...formData, dateFrom: date })}
                  required
                />
                <DatePicker
                  label="Tanggal Selesai"
                  value={formData.dateTo}
                  onChange={(date) => setFormData({ ...formData, dateTo: date })}
                  required
                />
              </div>

              {/* Budget Harian */}
              <div>
                <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1 flex items-center justify-between">
                  <span>Budget Harian (Opsional)</span>
                  <span className="text-[10px] text-zinc-400 font-normal">Per orang</span>
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-zinc-400">
                    <Wallet className="w-4 h-4 text-emerald-600" />
                  </div>
                  <input
                    type="text"
                    value={formData.budget}
                    onChange={(e) =>
                      setFormData({ ...formData, budget: e.target.value })
                    }
                    className="w-full pl-10 pr-3.5 py-2.5 border border-zinc-300 dark:border-zinc-700 rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none transition-all shadow-sm"
                    placeholder="Contoh: 500.000 atau 1.000.000"
                  />
                </div>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {['300.000', '500.000', '1.000.000', '2.000.000'].map((b) => (
                    <button
                      key={b}
                      type="button"
                      onClick={() => setFormData({ ...formData, budget: b })}
                      className="text-[10px] px-2 py-0.5 rounded-md bg-zinc-100 hover:bg-emerald-50 dark:bg-zinc-800 dark:hover:bg-emerald-950/30 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 cursor-pointer"
                    >
                      Rp {b}
                    </button>
                  ))}
                </div>
              </div>

              {/* Preferensi Khusus */}
              <div>
                <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1">
                  Preferensi Khusus (Opsional)
                </label>
                <textarea
                  value={formData.preferences}
                  onChange={(e) =>
                    setFormData({ ...formData, preferences: e.target.value })
                  }
                  rows={2}
                  className="w-full px-3.5 py-2 border border-zinc-300 dark:border-zinc-700 rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none transition-all shadow-sm"
                  placeholder="Contoh: Wisata alam terbuka, kuliner khas, ramah anak..."
                />
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {['Wisata Budaya', 'Kuliner Khas', 'Pantai', 'Spot Foto Instagramable', 'Ramah Keluarga'].map((pref) => (
                    <button
                      key={pref}
                      type="button"
                      onClick={() => addPreference(pref)}
                      className={`text-[10px] px-2 py-0.5 rounded-md transition-all cursor-pointer ${
                        formData.preferences.includes(pref)
                          ? 'bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300 font-semibold border border-blue-300 dark:border-blue-700'
                          : 'bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-600 dark:text-zinc-400 border border-zinc-200 dark:border-zinc-700'
                      }`}
                    >
                      + {pref}
                    </button>
                  ))}
                </div>
              </div>

              {/* Tombol Submit 3D */}
              <button
                type="submit"
                disabled={loading}
                className="w-full btn-3d-primary bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-700 disabled:opacity-50 text-white font-bold py-3.5 px-5 rounded-2xl transition-all flex items-center justify-center gap-2 cursor-pointer shadow-lg shadow-blue-500/25"
              >
                {loading ? (
                  <>
                    <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Menyusun jadwal dari data OpenStreetMap...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5 text-amber-300" />
                    <span>Buat Itinerary Bergambar</span>
                    <ArrowRight className="w-4 h-4 ml-1" />
                  </>
                )}
              </button>

              {error && (
                <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-xs">
                  {error}
                </div>
              )}
            </form>
          </div>

          {/* Panel Hasil Itinerary (Bergambar & Visual 3D) */}
          <div className="lg:col-span-8">
            {itinerary ? (
              <div className="glass-card-3d rounded-3xl p-6 sm:p-8 border border-white/80 dark:border-zinc-800/80 shadow-2xl relative overflow-hidden space-y-6">
                {/* Header Hasil Itinerary */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-zinc-200/80 dark:border-zinc-800">
                  <div>
                    <div className="flex items-center gap-2 mb-1.5">
                      <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/40 px-3 py-1 rounded-full">
                        Rencana Perjalanan Bergambar
                      </span>
                      {itinerary.model && (
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 font-mono">
                          {itinerary.model}
                        </span>
                      )}
                    </div>
                    <h3 className="text-2xl sm:text-3xl font-black text-zinc-900 dark:text-white flex items-center gap-2">
                      <span>Eksplorasi {itinerary.destination}</span>
                    </h3>
                    <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1 flex items-center gap-1.5">
                      <Calendar className="w-3.5 h-3.5 text-blue-600" />
                      <span>Periode: {itinerary.dateFrom} s/d {itinerary.dateTo}</span>
                    </p>
                  </div>

                  {/* Switcher Tampilan (Visual Foto vs Teks) & Tombol Salin */}
                  <div className="flex items-center gap-2">
                    <div className="bg-zinc-100 dark:bg-zinc-800 p-1 rounded-xl flex items-center text-xs font-semibold">
                      <button
                        type="button"
                        onClick={() => setViewMode('visual')}
                        className={`px-3 py-1.5 rounded-lg transition-all flex items-center gap-1.5 cursor-pointer ${
                          viewMode === 'visual'
                            ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm font-bold'
                            : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900'
                        }`}
                      >
                        <Camera className="w-3.5 h-3.5" />
                        <span>Visual & Foto</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => setViewMode('text')}
                        className={`px-3 py-1.5 rounded-lg transition-all flex items-center gap-1.5 cursor-pointer ${
                          viewMode === 'text'
                            ? 'bg-white dark:bg-zinc-900 text-blue-600 dark:text-blue-400 shadow-sm font-bold'
                            : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900'
                        }`}
                      >
                        <FileText className="w-3.5 h-3.5" />
                        <span>Teks</span>
                      </button>
                    </div>

                    <button
                      type="button"
                      onClick={handleCopy}
                      className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 text-xs font-semibold shadow-sm flex items-center gap-1.5 transition-all cursor-pointer"
                      title="Salin teks itinerary ke clipboard"
                    >
                      {copied ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-600" />
                          <span>Tersalin!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Salin Teks</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Banner provenance jujur: sumber narasi & sumber data tempat */}
                <div className="flex flex-wrap items-center gap-2">
                  {itinerary.itinerarySource === 'ollama' && (
                    <span className="text-[11px] px-2.5 py-1 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 font-semibold border border-blue-200 dark:border-blue-900">
                      Narasi: Ollama (RAG ketat)
                      {itinerary.aiModel ? ` · ${itinerary.aiModel}` : ''}
                    </span>
                  )}
                  {itinerary.itinerarySource === 'template' && (
                    <span className="text-[11px] px-2.5 py-1 rounded-lg bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 font-semibold border border-amber-200 dark:border-amber-900">
                      Narasi: template non-AI (data OpenStreetMap)
                    </span>
                  )}
                  {itinerary.itinerarySource === 'none' && (
                    <span className="text-[11px] px-2.5 py-1 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 font-semibold border border-rose-200 dark:border-rose-900">
                      Tidak ada data tempat nyata
                    </span>
                  )}
                  <span className="text-[11px] px-2.5 py-1 rounded-lg bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300 font-medium border border-zinc-200 dark:border-zinc-700">
                    Data tempat: OpenStreetMap ·{' '}
                    {itinerary.sourceVerified ? 'terverifikasi' : 'belum terverifikasi'}
                  </span>
                  {itinerary.placesLoading && (
                    <span className="text-[11px] px-2.5 py-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 font-medium border border-indigo-200 dark:border-indigo-900">
                      Data OSM sedang diambil — muat ulang sebentar lagi
                    </span>
                  )}
                  {itinerary.scheduling?.hours_aware && (
                    <span className="text-[11px] px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 font-medium border border-emerald-200 dark:border-emerald-900">
                      Jadwal menghormati jam buka OpenStreetMap
                    </span>
                  )}
                </div>
                {itinerary.note && (
                  <p className="text-[11px] text-zinc-500 dark:text-zinc-400 leading-relaxed">
                    {itinerary.note}
                  </p>
                )}
                {itinerary.unscheduledPlaces?.length > 0 && (
                  <div className="text-[11px] rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300 px-3 py-2 leading-relaxed">
                    <span className="font-semibold">
                      Tidak dijadwalkan (di luar jam buka menurut OpenStreetMap):
                    </span>{' '}
                    {itinerary.unscheduledPlaces
                      .map((item: any) => item.name)
                      .filter(Boolean)
                      .join(', ')}
                  </div>
                )}

                {/* ===== MODE 1: TAMPILAN BERGAMBAR (VISUAL DENGAN FOTO TEMPAT) ===== */}
                {viewMode === 'visual' && (
                  <div className="space-y-8 animate-fade-in">
                    {/* A. REKOMENDASI PENGINAPAN UTAMA (DENGAN FOTO) */}
                    {itinerary.hotels && itinerary.hotels.length > 0 && (
                      <div className="bg-gradient-to-r from-blue-50/80 via-indigo-50/50 to-white dark:from-zinc-900/90 dark:via-zinc-900/60 dark:to-zinc-900 border border-blue-100 dark:border-zinc-800 rounded-3xl p-5 shadow-sm">
                        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-blue-700 dark:text-blue-300 mb-3">
                          <Building2 className="w-4 h-4" />
                          <span>Rekomendasi Tempat Menginap Pilihan</span>
                        </div>

                        <div className="flex flex-col md:flex-row gap-5 items-center">
                          <div className="relative w-full md:w-56 h-40 rounded-2xl overflow-hidden shadow-md flex-shrink-0 group">
                            {itinerary.hotels[0].image_url ? (
                              <img
                                src={itinerary.hotels[0].image_url}
                                alt={itinerary.hotels[0].name}
                                className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center bg-zinc-100 dark:bg-zinc-800">
                                <Building2 className="w-7 h-7 text-zinc-400" />
                              </div>
                            )}
                            {itinerary.hotels[0].rating != null && (
                              <div className="absolute top-2 left-2 bg-zinc-950/70 backdrop-blur-md px-2 py-0.5 rounded-lg text-[11px] font-bold text-amber-300 flex items-center gap-1">
                                <Star className="w-3 h-3 fill-amber-300" />
                                <span>{itinerary.hotels[0].rating}</span>
                              </div>
                            )}
                          </div>

                          <div className="flex-1 w-full">
                            <h4 className="text-lg font-bold text-zinc-900 dark:text-white leading-snug">
                              {itinerary.hotels[0].name}
                            </h4>
                            <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5 flex items-center gap-1">
                              <MapPin className="w-3.5 h-3.5 text-rose-500 flex-shrink-0" />
                              <span>{itinerary.hotels[0].location || 'Lokasi tidak disebutkan provider'}</span>
                            </p>

                            {itinerary.hotels[0].amenities && (
                              <div className="flex flex-wrap gap-1.5 mt-2.5">
                                {itinerary.hotels[0].amenities.slice(0, 4).map((am: string, i: number) => (
                                  <span
                                    key={i}
                                    className="text-[10px] font-medium px-2 py-0.5 rounded-md bg-white dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700"
                                  >
                                    ✓ {am}
                                  </span>
                                ))}
                              </div>
                            )}

                            <div className="flex items-center justify-between mt-3 pt-3 border-t border-zinc-200/60 dark:border-zinc-800">
                              <div>
                                <span className="text-[11px] text-zinc-400 block">
                                  {itinerary.hotels[0].price_formatted
                                    ? 'Harga indikatif dari provider'
                                    : 'Harga tidak tersedia dari provider'}
                                </span>
                                <span className="text-base font-extrabold text-blue-600 dark:text-blue-400">
                                  {itinerary.hotels[0].price_formatted || '—'}
                                  {itinerary.hotels[0].price_formatted && (
                                    <span className="text-xs font-normal text-zinc-400"> / malam</span>
                                  )}
                                </span>
                                <span className="block text-[10px] text-zinc-500 dark:text-zinc-400 mt-0.5">
                                  {itinerary.hotels[0].note ||
                                    'Harga indikatif dari provider; bukan ketersediaan live.'}
                                </span>
                              </div>
                              <a
                                href={itinerary.hotels[0].booking_url || '#'}
                                target="_blank"
                                rel="noopener noreferrer"
                                title="Travel OS tidak memesan kamar; buka situs resmi untuk tarif sebenarnya"
                                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-sm transition-all flex items-center gap-1.5"
                              >
                                <span>Lihat di Provider</span>
                                <ExternalLink className="w-3.5 h-3.5" />
                              </a>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* B. TIMELINE JADWAL HARIAN (LENGKAP DENGAN FOTO SETIAP TEMPAT) */}
                    <div className="space-y-8">
                      <div className="flex items-center justify-between">
                        <h4 className="text-lg font-black text-zinc-900 dark:text-white flex items-center gap-2">
                          <Clock className="w-5 h-5 text-blue-600" />
                          <span>Rangkaian Jadwal Harian Terstruktur</span>
                        </h4>
                        <span className="text-xs text-zinc-500 font-medium">
                          {itinerary.days?.length ?? 0} Hari Perjalanan
                        </span>
                      </div>

                      {itinerary.days && itinerary.days.length > 0 ? (
                        itinerary.days.map((day: any, dIdx: number) => (
                          <div
                            key={dIdx}
                            className="rounded-3xl border border-zinc-200/80 dark:border-zinc-800 bg-white/50 dark:bg-zinc-900/50 backdrop-blur-sm p-5 sm:p-6 space-y-4"
                          >
                            {/* Judul Hari */}
                            <div className="flex items-center justify-between pb-3 border-b border-zinc-200/60 dark:border-zinc-800">
                              <div className="flex items-center gap-2.5">
                                <div className="w-8 h-8 rounded-xl bg-blue-600 text-white font-black text-sm flex items-center justify-center shadow-md">
                                  H{day.dayNumber || dIdx + 1}
                                </div>
                                <div>
                                  <h5 className="text-base font-bold text-zinc-900 dark:text-white">
                                    {day.title || `Hari ke-${day.dayNumber}`}
                                  </h5>
                                  <p className="text-[11px] text-zinc-500">
                                    {day.date || `Hari ke-${dIdx + 1}`}
                                  </p>
                                </div>
                              </div>
                            </div>

                            {/* Daftar Aktivitas dalam Hari Ini */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                              {day.activities &&
                                day.activities.map((act: any, aIdx: number) => {
                                  const isFood = act.category?.toLowerCase().includes('kuliner');
                                  const isHotel = act.category?.toLowerCase().includes('akomodasi');

                                  return (
                                    <div
                                      key={aIdx}
                                      className="rounded-2xl border border-zinc-200/70 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden shadow-sm hover:shadow-md transition-all flex flex-col justify-between group"
                                    >
                                      {/* Foto Tempat (hanya bila sumber nyata menyediakannya) */}
                                      <div className="relative w-full h-44 overflow-hidden bg-zinc-100 dark:bg-zinc-800">
                                        {act.image_url ? (
                                          <img
                                            src={act.image_url}
                                            alt={act.title}
                                            className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
                                          />
                                        ) : (
                                          <div className="w-full h-full flex flex-col items-center justify-center gap-1 text-zinc-400">
                                            {isFood ? (
                                              <Utensils className="w-6 h-6" />
                                            ) : (
                                              <Camera className="w-6 h-6" />
                                            )}
                                            <span className="text-[10px]">Foto belum tersedia</span>
                                          </div>
                                        )}
                                        <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/70 via-transparent to-zinc-950/30 pointer-events-none" />

                                        {/* Kategori Badge */}
                                        <div className="absolute top-3 left-3">
                                          <span
                                            className={`text-[10px] font-bold px-2.5 py-1 rounded-full backdrop-blur-md shadow-sm flex items-center gap-1 ${
                                              isFood
                                                ? 'bg-amber-500/90 text-white'
                                                : isHotel
                                                ? 'bg-blue-600/90 text-white'
                                                : 'bg-emerald-600/90 text-white'
                                            }`}
                                          >
                                            {isFood ? <Utensils className="w-3 h-3" /> : isHotel ? <Building2 className="w-3 h-3" /> : <Camera className="w-3 h-3" />}
                                            <span>{act.category || 'Destinasi'}</span>
                                          </span>
                                        </div>

                                        {/* Waktu Pelaksanaan */}
                                        <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between text-white text-xs">
                                          <span className="font-bold flex items-center gap-1 bg-zinc-950/60 backdrop-blur-md px-2 py-0.5 rounded-md">
                                            <Clock className="w-3 h-3 text-amber-300" />
                                            <span>{act.time}</span>
                                          </span>
                                          {act.rating && (
                                            <span className="text-[11px] font-semibold text-amber-300 bg-zinc-950/60 backdrop-blur-md px-2 py-0.5 rounded-md flex items-center gap-1">
                                              <Star className="w-3 h-3 fill-amber-300" />
                                              <span>{act.rating}</span>
                                            </span>
                                          )}
                                        </div>
                                      </div>

                                      {/* Deskripsi & Detail */}
                                      <div className="p-4 flex-1 flex flex-col justify-between">
                                        <div>
                                          <h6 className="font-bold text-sm text-zinc-900 dark:text-white leading-snug mb-1">
                                            {act.title}
                                          </h6>
                                          <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed mb-3">
                                            {act.description}
                                          </p>
                                        </div>

                                        <div className="pt-3 border-t border-zinc-100 dark:border-zinc-800 flex items-start justify-between gap-2 text-[11px]">
                                          <span className="text-zinc-500 flex items-center gap-1 truncate max-w-[150px]">
                                            <MapPin className="w-3 h-3 text-rose-500 flex-shrink-0" />
                                            <span>{act.location || 'Lokasi tidak disebutkan'}</span>
                                          </span>
                                          <span className="text-right text-zinc-500 dark:text-zinc-400">
                                            {act.entrance_fee && (
                                              <span className="block">HTM: {act.entrance_fee}</span>
                                            )}
                                            {act.opening_hours ? (
                                              <span className="block">Jam: {act.opening_hours}</span>
                                            ) : (
                                              <span className="block text-zinc-400 dark:text-zinc-500">
                                                Jam buka belum diketahui
                                              </span>
                                            )}
                                          </span>
                                        </div>

                                        <a
                                          href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                                            act.title + ' ' + itinerary.destination
                                          )}`}
                                          target="_blank"
                                          rel="noopener noreferrer"
                                          className="mt-3 w-full py-1.5 rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 text-[11px] font-semibold text-center transition-all flex items-center justify-center gap-1"
                                        >
                                          <span>Buka di Google Maps</span>
                                          <ExternalLink className="w-3 h-3" />
                                        </a>
                                      </div>
                                    </div>
                                  );
                                })}
                            </div>
                          </div>
                        ))
                      ) : (
                        <div className="rounded-2xl border border-dashed border-zinc-300 dark:border-zinc-700 p-6 text-center text-sm text-zinc-500 dark:text-zinc-400 leading-relaxed">
                          {itinerary.placesLoading
                            ? 'Data tempat sedang diambil dari OpenStreetMap. Klik "Buat Itinerary Bergambar" lagi sebentar lagi.'
                            : 'Tidak ada tempat wisata/kuliner nyata (OpenStreetMap) untuk destinasi ini, sehingga itinerary tidak dapat disusun. Travel OS tidak mengarang tempat.'}
                        </div>
                      )}
                    </div>

                    {/* C. GALERI TEMPAT YANG DIREKOMENDASIKAN */}
                    <div className="pt-4 border-t border-zinc-200/80 dark:border-zinc-800 space-y-4">
                      <div className="flex items-center justify-between">
                        <h4 className="text-lg font-black text-zinc-900 dark:text-white flex items-center gap-2">
                          <Camera className="w-5 h-5 text-blue-600" />
                          <span>Galeri Tempat Wisata & Kuliner di {itinerary.destination}</span>
                        </h4>
                        <span className="text-xs text-zinc-400">Foto bila tersedia dari sumber</span>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                        {itinerary.attractions?.map((spot: any, sIdx: number) => (
                          <div
                            key={`spot-${sIdx}`}
                            className="relative h-36 rounded-2xl overflow-hidden shadow-sm border border-zinc-200/60 dark:border-zinc-800 group bg-zinc-100 dark:bg-zinc-800"
                          >
                            {spot.image_url ? (
                              <img
                                src={spot.image_url}
                                alt={spot.name}
                                className="w-full h-full object-cover group-hover:scale-110 transition-all duration-500"
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center">
                                <Camera className="w-6 h-6 text-zinc-400" />
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/80 via-zinc-950/20 to-transparent p-2.5 flex flex-col justify-end text-white pointer-events-none">
                              <span className="text-[10px] font-semibold text-emerald-400 uppercase tracking-wider">
                                {spot.category || 'Wisata'}
                              </span>
                              <h6 className="text-xs font-bold leading-tight line-clamp-1">
                                {spot.name}
                              </h6>
                              <p className="text-[10px] text-zinc-300 mt-0.5">
                                HTM: {spot.entrance_fee || 'Belum diketahui'}
                              </p>
                            </div>
                          </div>
                        ))}

                        {itinerary.culinary?.map((food: any, fIdx: number) => (
                          <div
                            key={`food-${fIdx}`}
                            className="relative h-36 rounded-2xl overflow-hidden shadow-sm border border-zinc-200/60 dark:border-zinc-800 group bg-zinc-100 dark:bg-zinc-800"
                          >
                            {food.image_url ? (
                              <img
                                src={food.image_url}
                                alt={food.name}
                                className="w-full h-full object-cover group-hover:scale-110 transition-all duration-500"
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center">
                                <Utensils className="w-6 h-6 text-zinc-400" />
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/80 via-zinc-950/20 to-transparent p-2.5 flex flex-col justify-end text-white pointer-events-none">
                              <span className="text-[10px] font-semibold text-amber-400 uppercase tracking-wider">
                                Kuliner
                              </span>
                              <h6 className="text-xs font-bold leading-tight line-clamp-1">
                                {food.name}
                              </h6>
                              {food.price_range && (
                                <p className="text-[10px] text-zinc-300 mt-0.5">{food.price_range}</p>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>

                      {!itinerary.attractions?.some((s: any) => s.image_url) &&
                        !itinerary.culinary?.some((f: any) => f.image_url) &&
                        ((itinerary.attractions?.length || itinerary.culinary?.length) > 0) && (
                          <p className="text-[11px] text-zinc-400">
                            OpenStreetMap belum menyediakan foto untuk tempat di destinasi ini.
                          </p>
                        )}
                    </div>
                  </div>
                )}

                {/* ===== MODE 2: TAMPILAN TEKS MARKDOWN ===== */}
                {viewMode === 'text' && (
                  <div className="prose dark:prose-invert max-w-none text-zinc-800 dark:text-zinc-200 text-sm whitespace-pre-line leading-relaxed bg-zinc-50 dark:bg-zinc-800/40 p-6 rounded-2xl border border-zinc-200/60 dark:border-zinc-800 animate-fade-in">
                    {itinerary.content}
                  </div>
                )}
              </div>
            ) : (
              /* STUNNING 3D EMPTY STATE */
              <div className="glass-card-3d rounded-3xl p-6 sm:p-7 border border-white/60 dark:border-zinc-800/80 shadow-2xl text-center relative overflow-hidden group">
                <div className="relative mx-auto w-44 h-44 sm:w-52 sm:h-52 mb-4 rounded-3xl overflow-hidden shadow-2xl shadow-blue-500/15 border-2 border-white/80 dark:border-zinc-700/80 transform-style-3d hover:scale-105 transition-all duration-500 animate-float-3d">
                  <img
                    src="/images/map-3d.jpg"
                    alt="Peta Wisata 3D"
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/40 via-transparent to-transparent pointer-events-none" />
                  <div className="absolute bottom-2.5 left-2.5 right-2.5 bg-white/90 dark:bg-zinc-900/90 backdrop-blur-md py-1 px-2.5 rounded-xl border border-white/60 shadow-lg text-[10px] font-bold text-zinc-800 dark:text-zinc-200 flex items-center justify-center gap-1.5">
                    <Navigation className="w-3 h-3 text-blue-600 animate-bounce" />
                    <span>Rute Visual Berdimensi 3D</span>
                  </div>
                </div>

                <div className="max-w-md mx-auto space-y-1.5">
                  <h3 className="text-lg sm:text-xl font-black text-zinc-900 dark:text-white">
                    Itinerary Belum Dibuat
                  </h3>
                  <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed">
                    Pilih kota tujuan Anda dan tentukan tanggal mulai di sebelah kiri, lalu klik{' '}
                    <span className="font-semibold text-blue-600 dark:text-blue-400">
                      "Buat Itinerary Bergambar"
                    </span>{' '}
                    untuk menghasilkan jadwal harian dari tempat nyata (OpenStreetMap), dinarasikan Ollama bila aktif.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-8 pt-6 border-t border-zinc-100 dark:border-zinc-800 text-left">
                  <div className="p-3 rounded-2xl bg-blue-50/50 dark:bg-blue-950/20 border border-blue-100 dark:border-blue-900/30">
                    <div className="w-7 h-7 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-md mb-2">
                      <Clock className="w-4 h-4" />
                    </div>
                    <h4 className="text-xs font-bold text-zinc-900 dark:text-white">Jadwal Harian</h4>
                    <p className="text-[11px] text-zinc-500 mt-0.5">Waktu efisien dari pagi hingga malam</p>
                  </div>

                  <div className="p-3 rounded-2xl bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/30">
                    <div className="w-7 h-7 rounded-lg bg-indigo-600 text-white flex items-center justify-center shadow-md mb-2">
                      <Wallet className="w-4 h-4" />
                    </div>
                    <h4 className="text-xs font-bold text-zinc-900 dark:text-white">Anggaran Transparan</h4>
                    <p className="text-[11px] text-zinc-500 mt-0.5">Estimasi HTM & kuliner dalam Rupiah</p>
                  </div>

                  <div className="p-3 rounded-2xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900/30">
                    <div className="w-7 h-7 rounded-lg bg-emerald-600 text-white flex items-center justify-center shadow-md mb-2">
                      <Camera className="w-4 h-4" />
                    </div>
                    <h4 className="text-xs font-bold text-zinc-900 dark:text-white">Foto Nyata</h4>
                    <p className="text-[11px] text-zinc-500 mt-0.5">Tampilan visual destinasi & kuliner</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ItineraryPage() {
  return (
    <Suspense
      fallback={
        <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-16 text-center">
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-zinc-500 text-sm">Memuat AI Planner 3D...</p>
        </div>
      }
    >
      <ItineraryForm />
    </Suspense>
  );
}