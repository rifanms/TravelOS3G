'use client';

import { useState } from 'react';
import { ExternalLink, Ticket } from 'lucide-react';

import BookingLink from './BookingLink';
import {
  publishedBaseTariffs,
  publishedFares,
  publishedOriginsFor,
  type ReferenceMode,
} from '../data/published-rates';

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency', currency: 'IDR', maximumFractionDigits: 0,
});
const dates = new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeZone: 'UTC' });
const modeTitle: Record<ReferenceMode, string> = { train: 'Kereta', flight: 'Pesawat', ship: 'Kapal' };
const MAX_PER_MODE = 6;

function titleCase(value: string) {
  return value.replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function TripFares({ destination }: { destination: string }) {
  const origins = publishedOriginsFor(destination);
  const originOptions = origins.length ? origins : ['jakarta'];
  const [origin, setOrigin] = useState(originOptions[0]);
  const fares = publishedFares(origin, destination);
  const baseTariffs = publishedBaseTariffs(origin, destination);
  const modes = (['train', 'flight', 'ship'] as const).filter(
    (mode) => fares.some((fare) => fare.mode === mode),
  );

  return (
    <section
      aria-labelledby="trip-fares-heading"
      className="rounded-3xl border border-zinc-200/80 bg-white/60 p-5 dark:border-zinc-800 dark:bg-zinc-900/50 sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h4 id="trip-fares-heading" className="flex items-center gap-2 text-lg font-black">
          <Ticket className="h-5 w-5 text-emerald-600" />
          <span>Harga Tiket ke {titleCase(destination)}</span>
        </h4>
        <label className="flex items-center gap-2 text-xs font-semibold text-zinc-600 dark:text-zinc-300">
          Dari
          <select
            value={origin}
            onChange={(event) => setOrigin(event.target.value)}
            aria-label="Kota asal"
            className="min-h-9 rounded-lg border border-[var(--travel-field-edge)] bg-white px-2 py-1 text-sm dark:bg-zinc-800"
          >
            {originOptions.map((city) => (
              <option key={city} value={city}>{titleCase(city)}</option>
            ))}          </select>
        </label>
      </div>

      <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
        Tarif publik dari platform tiket dan sumber resmi; bisa berbeda dari harga saat memesan.
      </p>

      {fares.length === 0 ? (
        <p className="mt-4 rounded-2xl border border-dashed border-[var(--travel-field-edge)] p-4 text-sm text-zinc-500 dark:text-zinc-400">
          Belum ada tarif terverifikasi untuk {titleCase(origin)} → {titleCase(destination)}.
          Cek platform tiket untuk harga terkini.
        </p>
      ) : (
        <div className="mt-4 space-y-5">
          {modes.map((mode) => {
            const rows = fares.filter((fare) => fare.mode === mode);
            return (
              <div key={mode}>
                <h5 className="text-sm font-bold text-zinc-800 dark:text-zinc-200">
                  {modeTitle[mode]} <span className="font-normal text-zinc-500">({rows.length} tarif)</span>
                </h5>
                <ul className="mt-2 divide-y divide-zinc-200 dark:divide-zinc-700">
                  {rows.slice(0, MAX_PER_MODE).map((fare, index) => (
                    <li key={index} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                      <div className="min-w-0">
                        <p className="font-medium">{fare.service}</p>
                        <p className="text-xs text-zinc-500 dark:text-zinc-400">
                          {fare.platform}
                          {fare.date && <> · {dates.format(new Date(fare.date))}</>}
                          {!fare.date && fare.period && <> · {fare.period}</>}
                          {fare.segment && <> · {fare.segment}</>}
                          {fare.unit && <> · {fare.unit}</>}
                        </p>
                        {fare.note && <p className="text-[11px] text-zinc-500 dark:text-zinc-400">{fare.note}</p>}
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="font-semibold tabular-nums">{currency.format(fare.price)}</span>
                        <BookingLink mode={mode} href={fare.url} target="_blank" rel="noopener noreferrer" className="text-blue-700 dark:text-blue-300" title={`Sumber: ${fare.platform}`}>
                          <ExternalLink size={14} />
                        </BookingLink>
                      </div>
                    </li>
                  ))}
                </ul>
                {rows.length > MAX_PER_MODE && (
                  <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
                    +{rows.length - MAX_PER_MODE} tarif lain; buka halaman hasil untuk perbandingan lengkap.
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}

      {baseTariffs.length > 0 && (
        <details className="mt-4 rounded-2xl bg-zinc-50 p-3 text-sm dark:bg-zinc-800/50">
          <summary className="cursor-pointer font-semibold">
            Tarif dasar ekonomi kapal · KM 61/2023 ({baseTariffs.length} baris)
          </summary>
          <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
            Belum termasuk iuran wajib kecelakaan penumpang dan jasa pelabuhan. Jangan dijumlahkan dengan tarif acuan di atas.
          </p>
          <ul className="mt-2 grid gap-1 sm:grid-cols-2">
            {baseTariffs.map((tariff, index) => (
              <li key={index} className="flex justify-between gap-2 text-xs">
                <span>{tariff.service} · {tariff.type}</span>
                <span className="tabular-nums">{currency.format(tariff.price)}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
