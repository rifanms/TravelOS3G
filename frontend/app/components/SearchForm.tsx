'use client';

import { useState } from 'react';
import DatePicker from './DatePicker';
import { Train, Plane, Layers, Search, MapPin, Sparkles, ArrowRightLeft } from 'lucide-react';

type SearchFormProps = {
  onSearch: (data: any) => void;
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

export default function SearchForm({ onSearch, initialValues }: SearchFormProps) {
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  const next3Days = new Date(today);
  next3Days.setDate(today.getDate() + 4);

  const defaultDateFrom = tomorrow.toISOString().split('T')[0];
  const defaultDateTo = next3Days.toISOString().split('T')[0];

  const [formData, setFormData] = useState({
    origin: initialValues?.origin || 'Jakarta',
    destination: initialValues?.destination || 'Yogyakarta',
    dateFrom: initialValues?.dateFrom || defaultDateFrom,
    dateTo: initialValues?.dateTo || defaultDateTo,
    transportType: initialValues?.transportType || 'all',
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch(formData);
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
      className="glass-card-3d rounded-3xl p-6 sm:p-8 shadow-2xl border border-white/60 dark:border-zinc-800 transform-style-3d transition-all"
    >
      {/* Pilihan Moda Transportasi 3D Switcher */}
      <div className="mb-6">
        <label className="block text-xs font-bold uppercase tracking-wider text-zinc-500 dark:text-zinc-400 mb-2.5">
          Pilihan Moda Transportasi
        </label>
        <div className="grid grid-cols-3 gap-2 p-1.5 bg-zinc-100/90 dark:bg-zinc-800/90 backdrop-blur rounded-2xl border border-zinc-200/50 dark:border-zinc-700/50">
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'all' })}
            className={`py-2.5 px-3 text-xs sm:text-sm font-semibold rounded-xl transition-all flex items-center justify-center gap-2 cursor-pointer ${
              formData.transportType === 'all'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Layers className="w-4 h-4" />
            <span>Semua (Bandingkan)</span>
          </button>
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'train' })}
            className={`py-2.5 px-3 text-xs sm:text-sm font-semibold rounded-xl transition-all flex items-center justify-center gap-2 cursor-pointer ${
              formData.transportType === 'train'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Train className="w-4 h-4" />
            <span>Kereta Api (KAI)</span>
          </button>
          <button
            type="button"
            onClick={() => setFormData({ ...formData, transportType: 'flight' })}
            className={`py-2.5 px-3 text-xs sm:text-sm font-semibold rounded-xl transition-all flex items-center justify-center gap-2 cursor-pointer ${
              formData.transportType === 'flight'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25 scale-[1.02]'
                : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white'
            }`}
          >
            <Plane className="w-4 h-4" />
            <span>Pesawat Terbang</span>
          </button>
        </div>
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
              className="w-full pl-10 pr-4 py-3 border border-zinc-300 dark:border-zinc-700 rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:outline-none transition-all shadow-sm"
              placeholder="Contoh: Jakarta, Bandung, Surabaya"
              required
            />
          </div>
          <div className="flex flex-wrap gap-1 mt-2">
            <span className="text-[10px] text-zinc-400 self-center mr-1">Cepat:</span>
            {['Jakarta', 'Bandung', 'Surabaya', 'Semarang'].map((city) => (
              <button
                key={`orig-${city}`}
                type="button"
                onClick={() => setFormData({ ...formData, origin: city })}
                className="text-[10px] px-2 py-0.5 rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 cursor-pointer"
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
          className="hidden md:flex absolute top-7 left-1/2 -translate-x-1/2 w-8 h-8 rounded-full bg-white dark:bg-zinc-800 border border-zinc-300 dark:border-zinc-700 shadow-md items-center justify-center hover:scale-110 hover:border-blue-500 text-zinc-500 hover:text-blue-600 transition-all z-10 cursor-pointer"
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
              className="w-full pl-10 pr-4 py-3 border border-zinc-300 dark:border-zinc-700 rounded-xl bg-white dark:bg-zinc-800/90 text-zinc-900 dark:text-white placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:outline-none transition-all shadow-sm"
              placeholder="Contoh: Yogyakarta, Bali, Bandung, Malang"
              required
            />
          </div>
          <div className="flex flex-wrap gap-1 mt-2">
            <span className="text-[10px] text-zinc-400 self-center mr-1">Populer:</span>
            {['Yogyakarta', 'Bali', 'Bandung', 'Malang', 'Surabaya'].map((city) => (
              <button
                key={`dest-${city}`}
                type="button"
                onClick={() => setFormData({ ...formData, destination: city })}
                className="text-[10px] px-2 py-0.5 rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 border border-zinc-200 dark:border-zinc-700 cursor-pointer"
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
        className="mt-6 w-full btn-3d-primary bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-700 text-white font-bold py-3.5 px-6 rounded-2xl shadow-xl transition-all flex items-center justify-center gap-2 cursor-pointer"
      >
        <Search className="w-4 h-4" />
        <span>Bandingkan Harga Tiket & Temukan Rekomendasi</span>
      </button>
    </form>
  );
}