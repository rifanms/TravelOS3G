'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Hotel,
  MapPin,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from 'lucide-react';

import {
  breakerLabel,
  formatLatency,
  formatPercent,
  kindLabel,
  overallMessage,
  providerState,
  providerStateLabel,
  providerStateTone,
  summarizeProviders,
  type ProviderHealth,
  type ProviderHealthPayload,
  type ProviderState,
} from '@/app/lib/providerHealth';

const TONE_CLASSES: Record<string, string> = {
  green:
    'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:border-emerald-500/30',
  amber:
    'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/30',
  red:
    'bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-300 dark:border-red-500/30',
  zinc:
    'bg-zinc-100 text-zinc-600 border-zinc-200 dark:bg-zinc-800 dark:text-zinc-300 dark:border-zinc-700',
};

function formatTime(value?: string | null): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString('id-ID', {
    dateStyle: 'short',
    timeStyle: 'medium',
  });
}

function Metric({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-xl border border-zinc-200/80 dark:border-zinc-800 bg-zinc-50/60 dark:bg-zinc-950/40 px-3 py-2">
      <div className="text-[10px] font-bold  text-zinc-500 dark:text-zinc-400">
        {label}
      </div>
      <div className="text-sm font-black text-zinc-900 dark:text-white mt-0.5">
        {value}
      </div>
      {hint ? (
        <div className="text-[10px] text-zinc-500 dark:text-zinc-400 mt-0.5">
          {hint}
        </div>
      ) : null}
    </div>
  );
}

function StateIcon({ state }: { state: ProviderState }) {
  if (state === 'online') {
    return <CheckCircle2 className="w-4 h-4" aria-hidden="true" />;
  }
  if (state === 'degraded' || state === 'blocked') {
    return <XCircle className="w-4 h-4" aria-hidden="true" />;
  }
  if (state === 'ready') {
    return <Activity className="w-4 h-4" aria-hidden="true" />;
  }
  return <ShieldAlert className="w-4 h-4" aria-hidden="true" />;
}

function ProviderCard({ provider }: { provider: ProviderHealth }) {
  const state = providerState(provider);
  const tone = providerStateTone(state);
  const metrics = provider.metrics ?? {};
  const breaker = provider.breaker ?? {};

  return (
    <article className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 shadow-sm overflow-hidden">
      <div className="p-5 border-b border-zinc-100 dark:border-zinc-800 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-black text-zinc-900 dark:text-white">
            {provider.name ?? 'provider'}
          </h2>
          <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
            {kindLabel(provider.kind)} ·{' '}
            {provider.configured ? 'terkonfigurasi' : 'kredensial kosong'}
          </p>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold ${TONE_CLASSES[tone]}`}
        >
          <StateIcon state={state} />
          {providerStateLabel(state)}
        </span>
      </div>

      <div className="p-5 space-y-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <Metric label="Panggilan" value={String(metrics.calls ?? 0)} />
          <Metric label="Sukses" value={String(metrics.successes ?? 0)} />
          <Metric label="Gagal" value={String(metrics.failures ?? 0)} />
          <Metric label="Retry" value={String(metrics.retries ?? 0)} />
          <Metric label="Timeout" value={String(metrics.timeouts ?? 0)} />
          <Metric
            label="Latensi rata-rata"
            value={formatLatency(metrics.average_latency_ms)}
          />
          <Metric
            label="Success rate"
            value={formatPercent(metrics.success_rate)}
          />
          <Metric
            label="Penawaran terakhir"
            value={String(metrics.last_offer_count ?? 0)}
            hint="item berharga"
          />
        </div>

        <dl className="grid sm:grid-cols-2 gap-x-6 gap-y-2 text-xs">
          <div className="flex justify-between gap-3">
            <dt className="text-zinc-500 dark:text-zinc-400">Circuit breaker</dt>
            <dd className="font-bold text-zinc-800 dark:text-zinc-200">
              {breakerLabel(breaker.state)}
            </dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-zinc-500 dark:text-zinc-400">Gagal berturut-turut</dt>
            <dd className="font-bold text-zinc-800 dark:text-zinc-200">
              {breaker.consecutive_failures ?? 0} / {breaker.failure_threshold ?? '—'}
            </dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-zinc-500 dark:text-zinc-400">Sukses terakhir</dt>
            <dd className="font-bold text-zinc-800 dark:text-zinc-200">
              {formatTime(metrics.last_success_at ?? breaker.last_success_at)}
            </dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-zinc-500 dark:text-zinc-400">Gagal terakhir</dt>
            <dd className="font-bold text-zinc-800 dark:text-zinc-200">
              {formatTime(metrics.last_failure_at ?? breaker.last_failure_at)}
            </dd>
          </div>
        </dl>

        {breaker.state === 'open' &&
        typeof breaker.retry_after_seconds === 'number' ? (
          <p className="text-xs font-medium text-red-600 dark:text-red-400">
            Provider dilewati sekitar {Math.ceil(breaker.retry_after_seconds)} detik
            lagi agar tidak membebani sumber yang sedang bermasalah.
          </p>
        ) : null}

        {metrics.last_error ? (
          <div className="rounded-xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 px-3 py-2">
            <div className="text-[10px] font-bold  text-red-600 dark:text-red-300">
              Error terakhir
            </div>
            <p className="text-xs text-red-700 dark:text-red-200 mt-1 break-words">
              {metrics.last_error}
            </p>
          </div>
        ) : null}

        {provider.note ? (
          <p className="text-xs text-zinc-500 dark:text-zinc-400">{provider.note}</p>
        ) : null}
      </div>
    </article>
  );
}

export default function DataHealthPage() {
  const [data, setData] = useState<ProviderHealthPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastFetchedAt, setLastFetchedAt] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/providers/health', {
        cache: 'no-store',
      });
      const body = await response.json().catch(() => null);

      if (!response.ok) {
        setError(
          (body && typeof body.error === 'string' && body.error) ||
            `Backend menolak permintaan (HTTP ${response.status}).`
        );
        setData(null);
        return;
      }

      setData(body as ProviderHealthPayload);
      setError(null);
      setLastFetchedAt(new Date().toISOString());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Gagal menghubungi backend Travel OS.'
      );
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!autoRefresh) return;
    const timer = setInterval(() => {
      void load();
    }, 30000);
    return () => clearInterval(timer);
  }, [autoRefresh, load]);

  const providers = data?.providers ?? [];
  const summary = summarizeProviders(providers);
  const resilience = data?.resilience ?? {};
  const places = data?.places ?? {};
  const hotels = data?.hotels ?? {};

  return (
    <div className="bg-zinc-50 dark:bg-zinc-950 min-h-screen py-8">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="mt-3 text-3xl font-black text-zinc-900 dark:text-white">
              Kesehatan Sumber Data
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
              Status konfigurasi, circuit breaker, dan metrik runtime tiap
              provider. Metrik dihitung sejak backend terakhir dijalankan dan
              tidak pernah mengubah data yang tidak tersedia menjadi klaim
              harga live.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setAutoRefresh((value) => !value)}
              className={`px-3 py-2 rounded-xl border text-xs font-bold transition-colors ${
                autoRefresh
                  ? 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/10 dark:text-blue-300'
                  : 'border-zinc-200 bg-white text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300'
              }`}
            >
              Auto-refresh {autoRefresh ? 'aktif' : 'nonaktif'}
            </button>
            <button
              type="button"
              onClick={() => void load()}
              disabled={loading}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold shadow-md hover:bg-blue-700 disabled:opacity-60"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 ${loading ? 'motion-safe:animate-spin' : ''}`}
              />
              {loading ? 'Memuat…' : 'Muat ulang'}
            </button>
          </div>
        </header>

        {error ? (
          <div className="rounded-2xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 p-5">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-red-600 dark:text-red-400 shrink-0 mt-0.5" />
              <div>
                <h2 className="text-sm font-black text-red-700 dark:text-red-300">
                  Backend tidak dapat dihubungi
                </h2>
                <p className="text-xs text-red-700 dark:text-red-200 mt-1">
                  {error}
                </p>
                <p className="text-xs text-red-600/80 dark:text-red-300/80 mt-2">
                  Jalankan backend (<code>uvicorn src.main:app</code>) lalu muat
                  ulang halaman ini. Panel tidak menampilkan status palsu saat
                  backend mati.
                </p>
              </div>
            </div>
          </div>
        ) : null}

        <section className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4">
            <div className="text-xs font-bold text-zinc-500 dark:text-zinc-400">
              Provider terdaftar
            </div>
            <div className="text-2xl font-black text-zinc-900 dark:text-white mt-1">
              {summary.total}
            </div>
          </div>
          <div className="rounded-2xl border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-emerald-500/10 p-4">
            <div className="text-xs font-bold text-emerald-700 dark:text-emerald-300">
              Pernah berhasil
            </div>
            <div className="text-2xl font-black text-emerald-800 dark:text-emerald-200 mt-1">
              {summary.online}
            </div>
          </div>
          <div className="rounded-2xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 p-4">
            <div className="text-xs font-bold text-red-700 dark:text-red-300">
              Gagal / dilewati
            </div>
            <div className="text-2xl font-black text-red-800 dark:text-red-200 mt-1">
              {summary.degraded + summary.blocked}
            </div>
          </div>
          <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4">
            <div className="text-xs font-bold text-zinc-500 dark:text-zinc-400">
              Tidak aktif
            </div>
            <div className="text-2xl font-black text-zinc-900 dark:text-white mt-1">
              {summary.inactive}
            </div>
          </div>
        </section>

        <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 px-5 py-4">
          <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
            {overallMessage(summary)}
          </p>
          <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">
            Terakhir diperiksa: {formatTime(lastFetchedAt ?? data?.timestamp)} ·
            Kebijakan: retry {resilience.retry_attempts ?? 0}× dengan backoff{' '}
            {resilience.retry_backoff_seconds ?? 0}s, breaker membuka setelah{' '}
            {resilience.breaker_failure_threshold ?? '—'} kegagalan berturut-turut
            selama {resilience.breaker_recovery_seconds ?? '—'}s.
          </p>
        </div>

        <section className="space-y-4">
          <h2 className="text-lg font-black text-zinc-900 dark:text-white">
            Provider tiket
          </h2>
          {providers.length === 0 && !error ? (
            <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 text-sm text-zinc-500 dark:text-zinc-400">
              Tidak ada provider yang dilaporkan backend.
            </div>
          ) : (
            <div className="grid lg:grid-cols-2 gap-4">
              {providers.map((provider, index) => (
                <ProviderCard
                  key={provider.name ?? `provider-${index}`}
                  provider={provider}
                />
              ))}
            </div>
          )}
        </section>

        <section className="grid lg:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              <h2 className="text-sm font-black text-zinc-900 dark:text-white">
                Sumber tempat wisata &amp; kuliner
              </h2>
            </div>
            <dl className="mt-3 space-y-2 text-xs">
              <div className="flex justify-between gap-3">
                <dt className="text-zinc-500 dark:text-zinc-400">Sumber</dt>
                <dd className="font-bold text-zinc-800 dark:text-zinc-200">
                  {places.source ?? '—'}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-zinc-500 dark:text-zinc-400">Geocoder</dt>
                <dd className="font-bold text-zinc-800 dark:text-zinc-200">
                  {places.geocoder ?? '—'}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-zinc-500 dark:text-zinc-400">Overpass</dt>
                <dd className="font-bold text-zinc-800 dark:text-zinc-200 break-all text-right">
                  {places.overpass ?? '—'}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-zinc-500 dark:text-zinc-400">
                  Enrichment Google
                </dt>
                <dd className="font-bold text-zinc-800 dark:text-zinc-200">
                  {places.google_places_enabled
                    ? 'Aktif (foto & rating)'
                    : 'Tidak aktif (tanpa API key)'}
                </dd>
              </div>
            </dl>
            <p className="mt-3 flex items-start gap-2 text-xs text-zinc-500 dark:text-zinc-400">
              <MapPin className="w-3.5 h-3.5 shrink-0 mt-0.5" />
              Data tempat berasal dari OpenStreetMap. Ketiadaan foto/rating
              berarti datanya memang tidak tersedia.
            </p>
          </div>

          <div className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
            <div className="flex items-center gap-2">
              <Hotel className="w-4 h-4 text-amber-600 dark:text-amber-400" />
              <h2 className="text-sm font-black text-zinc-900 dark:text-white">
                Harga penginapan
              </h2>
            </div>
            <p className="mt-3 text-xs text-zinc-600 dark:text-zinc-400">
              {hotels.reason ??
                'Status API harga hotel belum dilaporkan backend.'}
            </p>
            <p className="mt-2 text-xs font-medium text-amber-700 dark:text-amber-300">
              {hotels.fallback ??
                'Bila harga tidak tersedia, Travel OS hanya menampilkan tautan resmi.'}
            </p>
            <p className="mt-3 text-xs text-zinc-500 dark:text-zinc-400">
              Status harga API:{' '}
              <span className="font-bold">
                {hotels.price_api_available ? 'tersedia' : 'tidak tersedia'}
              </span>
            </p>
          </div>
        </section>
      </div>
    </div>
  );
}
