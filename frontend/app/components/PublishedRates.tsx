import { ExternalLink } from 'lucide-react';

import ResultPhoto, { servicePhotoKey } from './ResultPhoto';
import BookingLink from './BookingLink';
import { publishedBaseTariffs, publishedFares, publishedHotels, type ReferenceMode } from '../data/published-rates';

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency', currency: 'IDR', maximumFractionDigits: 0,
});
const dates = new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeZone: 'UTC' });
const title: Record<ReferenceMode, string> = { train: 'Kereta', flight: 'Pesawat', ship: 'Kapal' };

const providerLink = 'inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 dark:text-blue-300';

export function PublishedFares({ fares }: { fares: ReturnType<typeof publishedFares> }) {
  if (!fares.length) return null;

  return (
    <section aria-labelledby="published-fare-heading" className="glass-card-3d mb-6 rounded-2xl p-5">
      <h3 id="published-fare-heading" className="font-bold">Referensi tarif dari platform</h3>
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">
        Tarif publik diurutkan per moda. Tanggal di bawah mengikuti sumber dan bisa berbeda dari pencarian Anda.
        Periksa harga dan ketersediaan terkini sebelum memesan.
      </p>
      {(['train', 'flight', 'ship'] as const).map((mode) => {
        const rows = fares.filter((fare) => fare.mode === mode);
        if (!rows.length) return null;
        return (
          <section key={mode} className="mt-5">
            <h4 className="font-semibold">{title[mode]}</h4>
            <ul className="mt-2 divide-y divide-zinc-200 dark:divide-zinc-700">
              {rows.map((fare, index) => {
                const mediaKey = servicePhotoKey(mode, fare.service);
                const showPhoto = mediaKey !== undefined;
                return (
                  <li key={index} className={'grid gap-3 py-3 ' + (showPhoto ? 'sm:grid-cols-[9rem_minmax(0,1fr)_auto]' : 'sm:grid-cols-[minmax(0,1fr)_auto]')}>
                    {showPhoto && <ResultPhoto kind={mode} name={fare.service} />}
                    <div>
                      <p className="font-medium">{fare.service}</p>
                      <p className="text-sm text-zinc-600 dark:text-zinc-300">
                        {fare.date ? dates.format(new Date(fare.date)) : fare.period || 'Tanggal tarif tidak tercantum'}
                        {fare.segment && <> · {fare.segment}</>}
                        {fare.unit && <> · {fare.unit}</>}
                      </p>
                      {fare.note && (
                        <p className="text-xs text-zinc-500 dark:text-zinc-400">{fare.note}</p>
                      )}
                      <BookingLink mode={mode} href={fare.url} target="_blank" rel="noopener noreferrer" className={providerLink}>
                        Sumber: {fare.platform} <ExternalLink size={14} />
                      </BookingLink>
                      {fare.bookingUrl && (
                        <BookingLink mode={mode} href={fare.bookingUrl} target="_blank" rel="noopener noreferrer" className={providerLink + ' ml-3'}>
                          Cek tarif di Ferizy <ExternalLink size={14} />
                        </BookingLink>
                      )}
                    </div>
                    <p className="font-semibold tabular-nums">
                      {fare.from && 'Mulai dari '}{currency.format(fare.price)}
                    </p>
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </section>
  );
}

export function PublishedBaseTariffs({ tariffs }: { tariffs: ReturnType<typeof publishedBaseTariffs> }) {
  if (!tariffs.length) return null;
  return (
    <section aria-labelledby="base-tariff-heading" className="glass-card-3d mb-6 rounded-2xl p-5">
      <h3 id="base-tariff-heading" className="font-bold">Tarif dasar ekonomi kapal · Arsip KM 61 Tahun 2023</h3>
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">
        Tarif dasar belum termasuk iuran wajib kecelakaan penumpang dan jasa pelabuhan.
        Jangan menjumlahkan tarif dasar dengan tarif acuan di atas.
      </p>
      <ul className="mt-3 divide-y divide-zinc-200 dark:divide-zinc-700">
        {tariffs.map((tariff, index) => (
          <li key={index} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
            <span>{tariff.service} · {tariff.type} <span className="text-zinc-500">({tariff.unit})</span></span>
            <span className="font-semibold tabular-nums">{currency.format(tariff.price)}</span>
          </li>
        ))}
      </ul>
      <a href={tariffs[0].url} target="_blank" rel="noopener noreferrer" className={providerLink + ' mt-3'}>
        Sumber: KM 61/2023 di ppid.dephub.go.id <ExternalLink size={14} />
      </a>
    </section>
  );
}

export function PublishedHotels({ hotels }: { hotels: ReturnType<typeof publishedHotels> }) {
  if (!hotels.length) return null;
  return (
    <section aria-labelledby="published-hotel-heading" className="mb-6">
      <h3 id="published-hotel-heading" className="font-bold">Hotel dengan referensi tarif</h3>
      <p className="mb-3 mt-1 text-sm text-zinc-600 dark:text-zinc-300">
        Harga mulai dari yang tercantum di platform. Pilih tanggal menginap di situs penyedia untuk melihat tarif kamar.
      </p>
      <ul className="grid gap-4 md:grid-cols-2">
        {hotels.map((hotel) => (
          <li key={hotel.name} className="glass-card-3d overflow-hidden rounded-2xl">
            <img
              src={hotel.imageUrl} alt={hotel.name} width={330} height={220}
              loading="lazy" decoding="async" referrerPolicy="no-referrer"
              className="aspect-[3/2] w-full object-cover"
            />
            <div className="space-y-2 p-4">
              <h4 className="font-semibold">{hotel.name}</h4>
              <p className="text-sm">Mulai dari <b>{currency.format(hotel.price)}</b> per kamar per malam</p>
              <BookingLink mode="hotel" href={hotel.bookingUrl} target="_blank" rel="noopener noreferrer" className={providerLink}>
                Cek di {hotel.platform} <ExternalLink size={14} />
              </BookingLink>
              <p className="text-xs text-zinc-600 dark:text-zinc-300">
                <a className="underline" href={hotel.url}>Sumber tarif referensi</a>
              </p>
              <p className="text-xs text-zinc-600 dark:text-zinc-300">
                Foto <a className="underline" href={hotel.imagePage}>{hotel.author}</a>, Wikimedia Commons,
                {' '}<a className="underline" href={hotel.licenseUrl}>{hotel.license}</a>
              </p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
