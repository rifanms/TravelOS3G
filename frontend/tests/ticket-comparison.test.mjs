import assert from 'node:assert/strict';
import test from 'node:test';
import { compareTickets, ticketPlatform } from '../app/lib/ticket-comparison.ts';

const date = '2027-01-10';
const train = (ota, price, overrides = {}) => ({
  ota, price, currency: 'IDR', source_verified: true, confidence: 'live',
  train_number: '38', train_class: 'Eksekutif', origin_code: 'BD', dest_code: 'GMR',
  departure_time: '08:00', departure_date: date, ...overrides,
});

test('ranks minimum verified fares per platform and groups the same departure', () => {
  const [group] = compareTickets([
    train('Platform A', 220000), train('Platform B', 170000), train('Platform A', 150000),
    train('Platform C', 190000, { departure_time: '10:00' }),
    train('Simulasi', 1, { is_simulated: true }),
    train('Tanpa bukti', 1, { source_verified: false }),
    train('Di luar tanggal', 1, { departure_date: '2027-01-09' }),
  ], 'train', date, date);

  assert.deepEqual(group.tiers.map(({ label, offer }) => [label, offer.price]), [
    ['Termurah', 150000], ['Harga menengah', 170000], ['Termahal', 190000],
  ]);
  assert.deepEqual(group.sameTrips.map((trip) => trip.map(ticketPlatform)), [['Platform A', 'Platform B']]);
});

test('keeps indicative fares separate and leaves missing or tied tiers empty', () => {
  const groups = compareTickets([
    train('Platform A', 150000), train('Platform B', 150000),
    train('Platform C', 130000, { confidence: 'indicative' }),
    train('Tanggal tidak diketahui', 10000, { departure_date: undefined }),
    train('Harga bulanan', 10000, { confidence: 'indicative', price_basis: 'cheapest_in_month' }),
    train('Bukan IDR', 2, { currency: 'USD' }),
  ], 'train', date, date);
  assert.deepEqual(groups.map(({ confidence, tiers }) =>
    [confidence, tiers.map(({ label, offer }) => [label, offer.price])]), [
    ['live', [['Termurah', 150000]]], ['indicative', [['Termurah', 130000]]],
  ]);
});
