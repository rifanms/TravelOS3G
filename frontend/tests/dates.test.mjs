import test from 'node:test';
import assert from 'node:assert/strict';

import { localDateISO, tripDateDefaults } from '../app/lib/dates.ts';

test('localDateISO memakai tanggal lokal, bukan UTC', () => {
  // 1 Januari 2027 pukul 05.30 di Indonesia (UTC+7): UTC masih 31 Des 2026.
  const earlyMorning = new Date(2027, 0, 1, 5, 30);
  assert.equal(localDateISO(earlyMorning), '2027-01-01');
  assert.equal(localDateISO(new Date(2026, 11, 21, 23, 59)), '2026-12-21');
  assert.equal(localDateISO(new Date(2026, 8, 5)), '2026-09-05');
});

test('tripDateDefaults dihitung dari hari ini saat dipanggil', () => {
  assert.deepEqual(tripDateDefaults(4, new Date(2026, 11, 21, 1, 0)), {
    dateFrom: '2026-12-22',
    dateTo: '2026-12-25',
  });
  // Melewati pergantian bulan & tahun.
  assert.deepEqual(tripDateDefaults(4, new Date(2026, 11, 30, 23, 0)), {
    dateFrom: '2026-12-31',
    dateTo: '2027-01-03',
  });
});
