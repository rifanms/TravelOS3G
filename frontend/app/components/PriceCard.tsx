'use client';

import { Star, MapPin, Building2, Train, Plane, Clock, Bell, ExternalLink, ShieldCheck, AlertTriangle, Tag } from 'lucide-react';

type PriceCardProps = {
  source: string;
  itemType: 'train' | 'flight' | 'hotel' | 'kereta' | 'pesawat';
  price: number;
  details: any;
  onAddToWatchlist?: () => void;
};

const SOURCE_LABELS: Record<string, string> = {
  local_catalog: 'Katalog lokal Travel OS',
  nextjs_local_engine: 'Katalog lokal Travel OS (frontend)',
  offline_cache: 'Cache lokal Travel OS',
  no_live_provider: 'Tidak ada provider live',
  backend_unreachable: 'Backend tidak terjangkau',
  live_external: 'Provider live',
};

function providerLabel(details: any): string {
  if (!details) return 'sumber tidak diketahui';
  if (details.provider) return String(details.provider);
  if (details.data_source) return SOURCE_LABELS[details.data_source] || String(details.data_source);
  return 'sumber tidak diketahui';
}

// Tanggal penawaran (YYYY-MM-DD dari provider) -> label Indonesia yang ringkas.
function formatDateID(value?: string | null): string | null {
  if (!value) return null;
  const iso = String(value).slice(0, 10);
  const parsed = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toLocaleDateString('id-ID', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

export default function PriceCard({
  source,
  itemType,
  price,
  details,
  onAddToWatchlist,
}: PriceCardProps) {
  const isTrain = itemType === 'train' || itemType === 'kereta';
  const isFlight = itemType === 'flight' || itemType === 'pesawat';
  const isHotel = itemType === 'hotel';

  const isCheapest = details?.is_cheapest;
  // Empat status sumber data yang dibedakan dengan jelas:
  //   simulasi   -> katalog lokal (is_simulated)
  //   indikatif  -> harga provider yang di-cache (confidence="indicative")
  //   terverifikasi -> penawaran live dari provider
  //   belum terverifikasi -> ada harga tanpa penanda sumber
  const isSimulated = details?.is_simulated === true;
  const isVerified = details?.source_verified === true && !isSimulated;
  const isIndicative = isVerified && details?.confidence === 'indicative';
  const isUnverified = !isSimulated && !isVerified;
  const sourceLabel = providerLabel(details);

  // Kejujuran tanggal: provider agregat bisa mengembalikan tanggal di luar
  // rentang pencarian (mis. tarif termurah sebulan). Selalu tampilkan tanggal
  // penawaran dan beri peringatan bila di luar rentang yang diminta.
  const departureDateLabel = formatDateID(details?.departure_date);
  const priceBasis = details?.price_basis as string | undefined;
  let dateWarning: string | null = null;
  if (!isHotel && priceBasis && priceBasis !== 'requested_date') {
    const label = departureDateLabel || 'tidak diketahui';
    dateWarning =
      priceBasis === 'cheapest_in_month'
        ? `Tanggal penawaran ${label} adalah tarif TERMURAH pada bulan itu — bukan rentang tanggal yang Anda cari.`
        : `Tanggal penawaran ${label} berada di luar rentang tanggal pencarian Anda.`;
  }

  const formatIDR = (num: number) => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      maximumFractionDigits: 0,
    }).format(num);
  };

  return (
    <div
      className={`relative glass-card-3d rounded-3xl overflow-hidden transition-all duration-300 flex flex-col justify-between group ${
        isCheapest
          ? 'border-2 border-emerald-500/80 ring-2 ring-emerald-500/20 shadow-emerald-500/10'
          : 'border border-zinc-200/80 dark:border-zinc-800'
      }`}
    >
      {/* Badge Paling Murah 3D */}
      {isCheapest && (
        <div className="absolute top-3 left-3 z-10 bg-gradient-to-r from-emerald-600 to-teal-600 text-white text-[11px] font-bold px-3 py-1 rounded-full shadow-lg shadow-emerald-600/30 flex items-center gap-1.5 animate-pulse-glow">
          {isVerified ? (
            <ShieldCheck className="w-3.5 h-3.5 text-amber-300" />
          ) : (
            <Tag className="w-3.5 h-3.5 text-amber-300" />
          )}
          <span>
            {isVerified
              ? isIndicative
                ? 'Termurah (Harga Indikatif)'
                : 'Harga Termurah'
              : isSimulated
                ? 'Termurah (Data Simulasi)'
                : 'Termurah (Belum Terverifikasi)'}
          </span>
        </div>
      )}

      {/* Badge Sumber Data */}
      <div className="absolute top-3 right-3 z-10">
        <span
          className={`text-[10px] font-bold px-2.5 py-1 rounded-full flex items-center gap-1 shadow-md ${
            isIndicative
              ? 'bg-blue-600/90 text-white'
              : isVerified
                ? 'bg-emerald-600/90 text-white'
                : 'bg-amber-500/95 text-zinc-900'
          }`}
          title={
            isSimulated
              ? `${sourceLabel} (simulasi). Harga, jadwal, dan ketersediaan bukan data ${source} yang sesungguhnya.`
              : isIndicative
                ? `Harga indikatif dari ${sourceLabel} (data cache partner, bukan tarif real-time). Periksa tarif resmi di ${source}.`
                : isVerified
                  ? `Data diambil dari provider ${sourceLabel}.`
                  : `Harga ini tidak punya penanda sumber yang terverifikasi. Buka ${source} untuk memastikan tarif resmi.`
          }
        >
          {isIndicative ? (
            <Tag className="w-3 h-3" />
          ) : isVerified ? (
            <ShieldCheck className="w-3 h-3" />
          ) : (
            <AlertTriangle className="w-3 h-3" />
          )}
          <span>
            {isSimulated
              ? 'SIMULASI'
              : isIndicative
                ? 'HARGA INDIKATIF'
                : isVerified
                  ? 'DARI PROVIDER'
                  : 'BELUM TERVERIFIKASI'}
          </span>
        </span>
      </div>

      {/* GAMBAR KHUSUS UNTUK HOTEL / PENGINAPAN */}
      {isHotel && details?.image_url && (
        <div className="relative w-full h-44 overflow-hidden">
          <img
            src={details.image_url}
            alt={details.name || 'Hotel'}
            className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-zinc-950/70 via-transparent to-transparent pointer-events-none" />
          {details.rating && (
            <div className="absolute top-3 right-3 bg-zinc-950/70 backdrop-blur-md px-2.5 py-1 rounded-xl text-xs font-bold text-amber-300 flex items-center gap-1 shadow-md">
              <Star className="w-3.5 h-3.5 fill-amber-300 text-amber-300" />
              <span>{details.rating_count ? `${details.rating} (${details.rating_count})` : details.rating}</span>
            </div>
          )}
          <div className="absolute bottom-2.5 left-3 right-3 text-white">
            <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-md bg-blue-600/80 backdrop-blur-md">
              {details.category || 'Hotel'}
            </span>
          </div>
        </div>
      )}

      <div className="p-5 flex-1 flex flex-col justify-between">
        <div>
          {/* Header Kartu Transportasi (Kereta / Pesawat) */}
          {!isHotel && (
            <div className="flex justify-between items-start mb-3 pt-1">
              <div>
                <div className="flex items-center gap-1.5 mb-1">
                  <span className="p-1.5 rounded-lg bg-blue-50 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400">
                    {isTrain ? <Train className="w-4 h-4" /> : <Plane className="w-4 h-4" />}
                  </span>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
                    {isTrain ? 'Kereta Api' : 'Penerbangan'}
                  </span>
                </div>
                <h3 className="text-base font-bold text-zinc-900 dark:text-white leading-tight">
                  {isTrain
                    ? details.train_name || 'Kereta Api'
                    : details.airline || details.operator || 'Maskapai'}
                </h3>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
                  Platform: <span className="font-semibold text-blue-600 dark:text-blue-400">{source}</span>
                </p>
              </div>

              <div className="text-right">
                <p className="text-[10px] text-zinc-400">Tarif Tiket</p>
                <p className="text-lg font-black text-blue-600 dark:text-blue-400 tracking-tight">
                  {formatIDR(price)}
                </p>
              </div>
            </div>
          )}

          {/* Header Kartu Hotel jika ada gambar di atas */}
          {isHotel && (
            <div className="flex justify-between items-start mb-3">
              <div>
                <h3 className="text-base font-bold text-zinc-900 dark:text-white leading-tight">
                  {details.name || 'Hotel'}
                </h3>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5 flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-rose-500 flex-shrink-0" />
                  <span>{details.location || 'Area Strategis'}</span>
                </p>
              </div>
              <div className="text-right">
                <p className="text-[10px] text-zinc-400">Mulai dari</p>
                <p className="text-lg font-black text-blue-600 dark:text-blue-400 tracking-tight">
                  {formatIDR(price)}
                </p>
                <span className="text-[10px] text-zinc-400">/ malam</span>
              </div>
            </div>
          )}

          {/* Detail Konten */}
          <div className="space-y-2.5 py-3 border-y border-zinc-100 dark:border-zinc-800/80 text-sm">
            {/* KERETA API */}
            {isTrain && (
              <>
                <div className="flex justify-between items-center bg-zinc-50 dark:bg-zinc-800/60 p-2.5 rounded-2xl">
                  <div>
                    <p className="font-bold text-zinc-900 dark:text-white">
                      {details.departure_time || '--:--'}
                    </p>
                    <p className="text-[11px] text-zinc-500 truncate max-w-[110px]">
                      {details.origin_station || 'Stasiun Asal'}
                    </p>
                  </div>
                  <div className="text-center px-2">
                    <span className="text-[10px] text-zinc-400 font-medium">
                      {details.duration || 'Langsung'}
                    </span>
                    <div className="w-14 h-[2px] bg-zinc-300 dark:bg-zinc-700 my-0.5 relative mx-auto">
                      <div className="absolute -top-1 right-0 w-2 h-2 border-t-2 border-r-2 border-zinc-400 transform rotate-45" />
                    </div>
                    <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold">
                      {details.train_class || 'Ekonomi'}
                    </span>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-zinc-900 dark:text-white">
                      {details.arrival_time || '--:--'}
                    </p>
                    <p className="text-[11px] text-zinc-500 truncate max-w-[110px]">
                      {details.dest_station || 'Stasiun Tujuan'}
                    </p>
                  </div>
                </div>

                {isVerified && details.available_seats && (
                  <p className="text-xs text-amber-600 dark:text-amber-400 font-medium">
                    ⚡ Tersisa {details.available_seats} kursi lagi
                  </p>
                )}
                {(isSimulated || isUnverified) && (
                  <p className="text-xs text-zinc-500 dark:text-zinc-400">
                    Ketersediaan kursi tidak diverifikasi.
                  </p>
                )}
              </>
            )}

            {/* PESAWAT */}
            {isFlight && (
              <>
                <div className="flex justify-between items-center bg-zinc-50 dark:bg-zinc-800/60 p-2.5 rounded-2xl">
                  <div>
                    <p className="font-bold text-zinc-900 dark:text-white">
                      {details.departure_time || '--:--'}
                    </p>
                    {departureDateLabel && (
                      <p className="text-[10px] text-zinc-400">{departureDateLabel}</p>
                    )}
                    <p className="text-[11px] text-zinc-500 truncate max-w-[110px]">
                      {details.origin_airport || 'Bandara Asal'}
                    </p>
                  </div>
                  <div className="text-center px-2">
                    <span className="text-[10px] text-zinc-400 font-medium">
                      {details.duration || 'Langsung'}
                    </span>
                    <div className="w-14 h-[2px] bg-zinc-300 dark:bg-zinc-700 my-0.5 relative mx-auto">
                      <div className="absolute -top-1 right-0 w-2 h-2 border-t-2 border-r-2 border-zinc-400 transform rotate-45" />
                    </div>
                    <span className="text-[10px] text-zinc-400 font-mono">
                      {details.flight_number || 'Direct'}
                    </span>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-zinc-900 dark:text-white">
                      {details.arrival_time || '--:--'}
                    </p>
                    <p className="text-[11px] text-zinc-500 truncate max-w-[110px]">
                      {details.dest_airport || 'Bandara Tujuan'}
                    </p>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs text-zinc-600 dark:text-zinc-400">
                  <span>🧳 {details.baggage || 'Termasuk Bagasi'}</span>
                  <span className="text-blue-600 dark:text-blue-400 font-medium">
                    {details.flight_class || 'Ekonomi'}
                  </span>
                </div>

                {dateWarning && (
                  <p className="text-[11px] leading-snug text-amber-700 dark:text-amber-400 font-medium flex items-start gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                    <span>{dateWarning}</span>
                  </p>
                )}
              </>
            )}

            {/* HOTEL AMENITIES */}
            {isHotel && details.amenities && details.amenities.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {details.amenities.slice(0, 3).map((amenity: string, idx: number) => (
                  <span
                    key={`am-${idx}`}
                    className="text-[10px] px-2 py-0.5 rounded-md bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300"
                  >
                    ✓ {amenity}
                  </span>
                ))}
              </div>
            )}

            {/* Perbandingan Harga Antar Platform */}
            {details?.platform_comparison && (
              <div className="pt-1">
                <p className="text-[10px] font-bold text-zinc-500 dark:text-zinc-400 mb-1">
                  {isSimulated
                    ? 'Perbandingan Platform (estimasi katalog, bukan harga live):'
                    : 'Perbandingan Platform:'}
                </p>
                <div className="flex flex-wrap gap-1">
                  {Object.entries(details.platform_comparison).map(
                    ([plat, p]: [string, any]) => {
                      const isPlatCheapest = Number(p) === price;
                      const platName = plat.replace(/_/g, '.').toUpperCase();
                      return (
                        <span
                          key={plat}
                          className={`text-[10px] px-2 py-0.5 rounded-md border ${
                            isPlatCheapest
                              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800 font-bold'
                              : 'bg-zinc-50 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 border-zinc-200 dark:border-zinc-700'
                          }`}
                        >
                          {platName}: {formatIDR(Number(p))}
                        </span>
                      );
                    }
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Tombol Aksi 3D */}
        <div className="flex gap-2 mt-4 pt-1">
          {onAddToWatchlist && (
            <button
              type="button"
              onClick={onAddToWatchlist}
              className="px-3 py-2 text-xs font-semibold rounded-xl bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-800 dark:text-zinc-200 transition-colors flex items-center justify-center gap-1 cursor-pointer"
              title={
                isVerified
                  ? 'Simpan untuk memantau penurunan harga'
                  : 'Simpan item ini (harga tidak dipantau langsung dari OTA)'
              }
            >
              <Bell className="w-3.5 h-3.5" />
              <span>Pantau</span>
            </button>
          )}
          <a
            href={details.booking_url || '#'}
            target="_blank"
            rel="noopener noreferrer"
            title={
              isVerified
                ? undefined
                : `Travel OS tidak memesan tiket. ${sourceLabel} di sini ${isSimulated ? 'adalah simulasi' : 'belum terverifikasi'}; buka ${source} untuk melihat harga resmi.`
            }
            className="flex-1 btn-3d-primary bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white text-xs font-bold py-2.5 px-4 rounded-xl shadow-md transition-all text-center flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <span>{isVerified && !isIndicative ? `Pesan di ${source}` : `Buka ${source} untuk harga resmi`}</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>

        {isSimulated && (
          <p className="mt-2 text-[10px] leading-snug text-zinc-500 dark:text-zinc-400">
            Data simulasi dari {sourceLabel}. Travel OS tidak memesan tiket dan
            tidak mengambil harga dari {source}.
          </p>
        )}
        {isIndicative && (
          <p className="mt-2 text-[10px] leading-snug text-zinc-500 dark:text-zinc-400">
            Harga indikatif dari {sourceLabel} (data cache partner, bukan tarif
            real-time). Periksa tarif resmi di {source} sebelum memesan.
          </p>
        )}
        {isUnverified && (
          <p className="mt-2 text-[10px] leading-snug text-zinc-500 dark:text-zinc-400">
            Sumber harga ini belum terverifikasi. Buka {source} untuk memastikan
            tarif resmi.
          </p>
        )}
      </div>
    </div>
  );
}
