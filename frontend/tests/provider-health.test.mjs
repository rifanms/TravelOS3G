import test from 'node:test';
import assert from 'node:assert/strict';

import {
  breakerLabel,
  formatLatency,
  formatPercent,
  kindLabel,
  normalizeBreakerState,
  overallMessage,
  providerState,
  providerStateLabel,
  providerStateTone,
  summarizeProviders,
} from '../app/lib/providerHealth.ts';

test('normalizeBreakerState hanya menerima tiga keadaan resmi', () => {
  assert.equal(normalizeBreakerState('closed'), 'closed');
  assert.equal(normalizeBreakerState('open'), 'open');
  assert.equal(normalizeBreakerState('half_open'), 'half_open');
  assert.equal(normalizeBreakerState('OPEN'), 'unknown');
  assert.equal(normalizeBreakerState(undefined), 'unknown');
});

test('breakerLabel tidak menampilkan status sehat palsu', () => {
  assert.equal(breakerLabel('closed'), 'Normal');
  assert.match(breakerLabel('open'), /Terbuka/);
  assert.equal(breakerLabel('half_open'), 'Uji pemulihan');
  assert.equal(breakerLabel(undefined), 'Belum diketahui');
});

test('providerState membedakan tidak aktif, siap, online, dan diblokir', () => {
  assert.equal(providerState({ configured: false }), 'inactive');
  assert.equal(
    providerState({ configured: true, breaker: { state: 'open' } }),
    'blocked'
  );
  assert.equal(
    providerState({
      configured: true,
      breaker: { state: 'closed' },
      metrics: { successes: 2, failures: 0 },
    }),
    'online'
  );
  assert.equal(
    providerState({
      configured: true,
      breaker: { state: 'closed' },
      metrics: { successes: 0, failures: 1 },
    }),
    'degraded'
  );
  assert.equal(
    providerState({ configured: true, breaker: { state: 'closed' } }),
    'ready'
  );
});

test('available=false selalu berarti provider sedang dilewati', () => {
  assert.equal(
    providerState({
      configured: true,
      available: false,
      breaker: { state: 'closed' },
      metrics: { successes: 5 },
    }),
    'blocked'
  );
});

test('label dan tone konsisten untuk tiap keadaan', () => {
  assert.equal(providerStateTone('online'), 'green');
  assert.equal(providerStateTone('ready'), 'amber');
  assert.equal(providerStateTone('degraded'), 'red');
  assert.equal(providerStateTone('blocked'), 'red');
  assert.equal(providerStateTone('inactive'), 'zinc');
  assert.match(providerStateLabel('inactive'), /Tidak aktif/);
});

test('summarizeProviders menghitung konfigurasi dan keadaan', () => {
  const summary = summarizeProviders([
    { configured: true, breaker: { state: 'closed' }, metrics: { successes: 1 } },
    { configured: true, breaker: { state: 'open' } },
    { configured: true, breaker: { state: 'closed' }, metrics: { failures: 1 } },
    { configured: false },
  ]);

  assert.deepEqual(summary, {
    total: 4,
    configured: 3,
    online: 1,
    degraded: 1,
    blocked: 1,
    inactive: 1,
    ready: 0,
  });
});

test('summarizeProviders aman untuk data kosong', () => {
  assert.deepEqual(summarizeProviders(undefined), {
    total: 0,
    configured: 0,
    online: 0,
    degraded: 0,
    blocked: 0,
    inactive: 0,
    ready: 0,
  });
});

test('overallMessage jujur saat provider diblokir atau tidak dikonfigurasi', () => {
  assert.match(
    overallMessage(summarizeProviders([{ configured: true, breaker: { state: 'open' } }])),
    /circuit breaker terbuka/i
  );
  assert.match(
    overallMessage(summarizeProviders([{ configured: false }])),
    /tautan resmi tanpa klaim harga/i
  );
  assert.match(overallMessage(summarizeProviders([])), /Belum ada provider/);
});

test('formatLatency & formatPercent memakai format Indonesia', () => {
  assert.equal(formatLatency(120), '120 ms');
  assert.equal(formatLatency(1500), '1,5 s');
  assert.equal(formatLatency(undefined), '—');
  assert.equal(formatPercent(0.666), '67%');
  assert.equal(formatPercent(null), '—');
});

test('kindLabel menerjemahkan jenis provider', () => {
  assert.equal(kindLabel('flight'), 'Penerbangan');
  assert.equal(kindLabel('train'), 'Kereta');
  assert.equal(kindLabel('hotel'), 'Penginapan');
  assert.equal(kindLabel('other'), 'other');
});
