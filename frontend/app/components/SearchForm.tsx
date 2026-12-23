'use client';

import { useEffect, useState } from 'react';
import DatePicker from './DatePicker';
import { tripDateDefaults } from '../lib/dates';
import { publishedRoutes } from '../data/published-rates';
import { Train, Plane, Ship, Layers, Search, MapPin, Sparkles, ArrowRightLeft } from 'lucide-react';

type SearchFormProps = {
  onSearch: (data: any) => void;
  pending?: boolean;
  initialValues?: {
    origin?: string;
    destination?: string;
    dateFrom?: string;
    dateTo?: string;
    transportType?: string;
  };
};

const POPULAR_CITIES = [
  'Jakarta',
  'Bandung',
  'Yogyakarta',
  'Surabaya',
  'Bali',
  'Malang',
  'Semarang',
  'Solo',
  'Medan',
  'Makassar',
];

export default function SearchForm({ onSearch, initialValues, pending = false }: SearchFormProps) {
  const [formData, setFormData] = useState({
    // Kota asal/tujuan sengaja kosong: pengguna mengisi sendiri (atau memilih
    // dari rute katalog / tombol cepat), bukan otomatis Jakarta–Yogyakarta.
    origin: initialValues?.origin || '',
    destination: initialValues?.destination || '',
    dateFrom: initialValues?.dateFrom || '',
    dateTo: initialValues?.dateTo || '',
    transportType: initialValues?.transportType || 'all',
  });

  // Tanggal default dihitung di browser (hari ini), bukan saat build: halaman
  // di-prerender sehingga `new Date()` di badan komponen akan basi.
  useEffect(() => {
    if (initialValues?.dateFrom && initialValues?.dateTo) return;
    const defaults = tripDateDefaults();
    setFormData((prev) => ({
      ...prev,
      dateFrom: prev.dateFrom || defaults.dateFrom,
      dateTo: prev.dateTo || defaults.dateTo,
    }));
  }, [initialValues?.dateFrom, initialValues?.dateTo]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!pending) onSearch(formData);
  };

  const swapLocations = () => {
    setFormData((prev) => ({
      ...prev,
      origin: prev.destination,
      destination: prev.origin,
    }));
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="glass-card-3d rounded-3xl p-6 sm:p-8 shadow-2xl border border-white/60 dark:border-zinc-800 transform-style-3d transition-colors"
    >
      {/* Pilihan Moda Transportasi 3D Switcher */}
      <div className="mb-6">
        <label className="block text-xs font-bold  text-zinc-500 dark:text-zinc-400 mb-2.5">
          Pilihan Moda Transportasi
        </label>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 p-1.5 bg-zinc-100/90 dark:bg-zinc-800/90 rounded-2xl border border-zinc-200/50 dark:border-zinc-700/50">
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'all' })}
            className={`min-h-11 px-1.5 py-2 text-xs sm:px-3 sm:text-sm font-semibold rounded-xl transition-colors flex items-center justify-center gap-1.5 cursor-pointer ${
              formData.transportType === 'all'
                ? 'bg-blue-700 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Layers className="h-4 w-4 shrink-0" />
            <span>Semua</span>
          </button>
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'train' })}
            className={`min-h-11 px-1.5 py-2 text-xs sm:px-3 sm:text-sm font-semibold rounded-xl transition-colors flex items-center justify-center gap-1.5 cursor-pointer ${
              formData.transportType === 'train'
                ? 'bg-blue-700 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Train className="h-4 w-4 shrink-0" />
            <span>Kereta api</span>
          </button>
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'flight' })}
            className={`min-h-11 px-1.5 py-2 text-xs sm:px-3 sm:text-sm font-semibold rounded-xl transition-colors flex items-center justify-center gap-1.5 cursor-pointer ${
              formData.transportType === 'flight'
                ? 'bg-blue-700 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Plane className="h-4 w-4 shrink-0" />
            <span>Pesawat</span>
          </button>
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'ship' })}
            className={`min-h-11 px-1.5 py-2 text-xs sm:px-3 sm:text-sm font-semibold rounded-xl transition-colors flex items-center justify-center gap-1.5 cursor-pointer ${
              formData.transportType === 'ship'
                ? 'bg-blue-700 text-white shadow-md'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Ship className="h-4 w-4 shrink-0" />
            <span>Kapal</span>
          </button>
        </div>
      </div>

      <div className="mb-5">
        <label htmlFor="published-route" className="mb-1.5 block text-xs font-semibold">
          Pilih rute dari katalog
        </label>
        <select
          id="published-route"
          value=""
          className="w-full rounded-xl border border-[var(--travel-field-edge)] bg-white px-3 py-2 text-sm dark:bg-zinc-800"
          onChange={(event) => {
            if (!event.target.value) return;
            const route = publishedRoutes[Number(event.target.value)];
            setFormData((previous) => ({
              ...previous,
              origin: route.origin,
              destination: route.destination,
              transportType: route.mode,
            }));
          }}
        >
          <option value="">Pilih rute atau isi asal dan tujuan sendiri</option>
          {(['train', 'flight', 'ship'] as const).map((mode) => (
            <optgroup key={mode} label={{ train: 'Kereta', flight: 'Pesawat', ship: 'Kapal' }[mode]}>
              {publishedRoutes.map((route, index) => route.mode === mode && (
                <option key={index} value={index}>{route.origin} → {route.destination}</option>
              ))}
            </optgroup>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5 relative">
        {/* Kota Asal */}
        <div>
          <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1.5">
            Kota Asal Keberangkatan
          </label>
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-zinc-400">
              <MapPin className="w-4 h-4 text-blue-600" />
            </div>
            <input
              type="text"
              value={formData.origin}
              onChange={(e) => setFormData({ ...formData, origin: e.target.value })}
              className="w-full pl-10 pr-4 py-3 border border-[var(--travel-field-edge)] rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:outline-none transition-colors shadow-sm"
              placeholder="Contoh: Jakarta, Bandung, Surabaya"
              required
            />
          </div>
          <div className="flex flex-wrap gap-1 mt-2">
            <span className="text-xs text-zinc-600 dark:text-zinc-300 self-center mr-1">Cepat:</span>
            {['Jakarta', 'Bandung', 'Surabaya', 'Semarang'].map((city) => (
              <button
                key={`orig-${city}`}
                type="button"
                onClick={() => setFormData({ ...formData, origin: city })}
                className="min-h-8 text-xs px-2 py-1 rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 cursor-pointer"
              >
                {city}
              </button>
            ))}
          </div>
        </div>

        {/* Swap Button for Desktop */}
        <button
          type="button"
          onClick={swapLocations}
          title="Tukar Asal dan Tujuan"
          className="hidden md:flex absolute top-7 left-1/2 -translate-x-1/2 w-8 h-8 rounded-full bg-white dark:bg-zinc-800 border border-[var(--travel-field-edge)] shadow-md items-center justify-center hover:scale-110 hover:border-blue-500 text-zinc-500 hover:text-blue-600 transition-colors z-10 cursor-pointer"
        >
          <ArrowRightLeft className="w-3.5 h-3.5" />
        </button>

        {/* Kota Tujuan */}
        <div>
          <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1.5">
            Destinasi Tujuan
          </label>
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-zinc-400">
              <MapPin className="w-4 h-4 text-indigo-600" />
            </div>
            <input
              type="text"
              value={formData.destination}
              onChange={(e) => setFormData({ ...formData, destination: e.target.value })}
              className="w-full pl-10 pr-4 py-3 border border-[var(--travel-field-edge)] rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:outline-none transition-colors shadow-sm"
              placeholder="Contoh: Yogyakarta, Bali, Bandung, Malang"
              required
            />
          </div>
          <div className="flex flex-wrap gap-1 mt-2">
            <span className="text-xs text-zinc-600 dark:text-zinc-300 self-center mr-1">Populer:</span>
            {['Yogyakarta', 'Bali', 'Bandung', 'Malang', 'Surabaya'].map((city) => (
              <button
                key={`dest-${city}`}
                type="button"
                onClick={() => setFormData({ ...formData, destination: city })}
                className="min-h-8 text-xs px-2 py-1 rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 cursor-pointer"
              >
                {city}
              </button>
            ))}
          </div>
        </div>

        {/* Tanggal Berangkat (Indonesian 3D DatePicker) */}
        <div>
          <DatePicker
            label="Tanggal Keberangkatan"
            value={formData.dateFrom}
            onChange={(val) => setFormData({ ...formData, dateFrom: val })}
            required
          />
        </div>

        {/* Tanggal Pulang / Selesai (Indonesian 3D DatePicker) */}
        <div>
          <DatePicker
            label="Tanggal Kepulangan / Selesai"
            value={formData.dateTo}
            onChange={(val) => setFormData({ ...formData, dateTo: val })}
            required
          />
        </div>
      </div>

      {/* Submit Button 3D */}
      <button
        type="submit"
        disabled={pending}
        className="bg-blue-700 mt-6 w-full btn-3d-primary text-white font-bold py-3.5 px-6 rounded-2xl transition-colors flex items-center justify-center gap-2 cursor-pointer disabled:cursor-wait disabled:opacity-70"
      >
        <Search className="h-4 w-4 shrink-0" />
        <span>Cari tiket</span>
      </button>
    </form>
  );
}