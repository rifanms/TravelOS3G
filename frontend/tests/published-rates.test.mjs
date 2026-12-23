import assert from 'node:assert/strict';
import test from 'node:test';
import { publishedBaseTariffs, publishedFares, publishedHotels, publishedOriginsFor, publishedRoutesFor } from '../app/data/published-rates.ts';
import { GUIDE_DESTINATIONS, GUIDE_PLACES, guidePlaceFor, guidePlacesFor } from '../app/data/guide-places.ts';

test('tarif referensi hanya dipakai untuk rute dan arah yang sesuai', () => {
  assert.deepEqual(publishedFares('Surabaya', 'Bali'), []);
  const balik = publishedFares('Yogyakarta', 'Jakarta');
  assert.ok(balik.length > 0, 'arah sebaliknya Yogyakarta → Jakarta harus terisi');
  assert.ok(balik.every(({ origin, destination }) => origin === 'yogyakarta' && destination === 'jakarta'));
  assert.ok(balik.every(({ url }) => url.startsWith('https://')));
  assert.deepEqual(publishedFares('Yogyakarta', 'Surabaya'), []);
  const jogja = publishedFares(' Jakarta ', 'Jogja');
  assert.ok(jogja.filter(({ mode }) => mode === 'flight').length >= 4);
  assert.ok(jogja.every(({ url }) => url.startsWith('https://')));
  const ferry = publishedFares('Pelabuhan Merak', 'Bakauheni');
  assert.ok(ferry.length > 0 && ferry.every(({ mode, period }) => mode === 'ship' && period));
  const ferryBalik = publishedFares('Bakauheni', 'Merak');
  assert.ok(ferryBalik.length > 0 && ferryBalik.every(({ mode, note }) => mode === 'ship' && note));
});

test('tarif tiket.com 21 Desember 2026 mempertahankan harga, jadwal, dan sumbernya', () => {
  const bandung = publishedFares('Jakarta', 'Bandung');
  const papandayan = bandung.filter(({ service }) => service === 'Papandayan · Ekonomi');
  assert.ok(papandayan.length >= 5);
  assert.ok(papandayan.every(({ price, date, url, segment }) =>
    typeof price === 'number' && price > 0 && date === '2026-12-21' && url.startsWith('https://') && segment?.includes('Gambir')));
  const semarang = publishedFares('Jakarta', 'Semarang');
  assert.ok(semarang.some(({ service, price }) => service === 'Tawang Jaya Premium · Eksekutif' && price === 420000));
  assert.ok(semarang.some(({ service, price }) => service === 'Brawijaya · Eksekutif' && price === 680000));
  const medan = publishedFares('Medan', 'Kisaran');
  assert.ok(medan.some(({ service, price }) => service === 'Putri Deli · Ekonomi' && price === 27000));
});

test('data panduan: acuan lintasan dua arah, acuan searah hanya satu arah, tarif dasar terpisah', () => {
  const merak = publishedFares('Merak', 'Bakauheni');
  const bakauheni = publishedFares('Bakauheni', 'Merak');
  assert.ok(merak.length > 0 && bakauheni.length > 0, 'acuan lintasan berlaku dua arah');
  assert.ok(merak.every(({ mode }) => mode === 'ship'));
  // Lembar → Jangkar "Acuan searah": tidak boleh muncul di arah sebaliknya.
  assert.ok(publishedFares('Lembar', 'Jangkar').length > 0);
  assert.deepEqual(publishedFares('Jangkar', 'Lembar'), []);
  // Tarif dasar KM 61/2023 terpisah dari tarif acuan.
  const base = publishedBaseTariffs('Bakauheni', 'Merak');
  assert.ok(base.length > 0 && base.every(({ price, url }) => price > 0 && url.includes('dephub')));
  const acuan = bakauheni.filter(({ note }) => note?.includes('Acuan lintasan'));
  assert.ok(acuan.length > 0);
  assert.ok(!acuan.some(({ platform }) => platform.includes('KM 61')));
});

test('tempat dari panduan memakai alamat dan tautan peta yang sama', () => {  const bajoe = guidePlacesFor('Bajoe');
  assert.equal(bajoe.length, 6);
  assert.equal(bajoe.filter(({ category }) => category === 'attraction').length, 3);
  assert.equal(bajoe.filter(({ category }) => category === 'culinary').length, 3);
  assert.ok(bajoe.every(({ mapsUrl, address }) => mapsUrl.startsWith('https://www.google.com/maps/') && address));
  assert.equal(GUIDE_DESTINATIONS.length, 45);
  assert.equal(GUIDE_PLACES.length, 270);
  assert.deepEqual(guidePlacesFor('Kota Yogyakarta'), guidePlacesFor('Yogyakarta'));
});

test('tautan peta panduan hanya dipakai bila nama cocok dengan aman', () => {
  // Persis.
  const exact = guidePlaceFor('Yogyakarta', 'Taman Sari Yogyakarta');
  assert.ok(exact?.mapsUrl.startsWith('https://www.google.com/maps/'));
  // Nama OSM/generik yang memuat nama panjang dari panduan.
  const contained = guidePlaceFor('Yogyakarta', 'Keraton Ngayogyakarta');
  assert.equal(contained?.name, 'Keraton Ngayogyakarta Hadiningrat');
  // Nama pendek/generik tidak boleh menarik tautan tempat lain.
  assert.equal(guidePlaceFor('Yogyakarta', 'Masjid'), undefined);
  assert.equal(guidePlaceFor('Yogyakarta', 'Taman'), undefined);
  // Tempat yang tidak ada di panduan.
  assert.equal(guidePlaceFor('Yogyakarta', 'Malioboro Mall'), undefined);
  // Destinasi yang tidak ada di panduan.
  assert.equal(guidePlaceFor('Jakarta', 'Taman Sari Yogyakarta'), undefined);
});

test('kota asal untuk halaman itinerary hanya berisi rute ke destinasi itu', () => {
  const origins = publishedOriginsFor('Bandung');
  assert.ok(origins.includes('jakarta'), 'Jakarta → Bandung harus tersedia');
  assert.equal(origins[0], 'jakarta', 'Jakarta diurutkan pertama');
  assert.ok(origins.every((origin) => publishedFares(origin, 'Bandung').length > 0 || publishedRoutesFor(origin, 'Bandung').length > 0));
  const bajoe = publishedOriginsFor('Bajoe');
  assert.deepEqual(bajoe, ['kolaka'], 'hanya Kolaka yang punya rute ke Bajoe menurut panduan');
});

test('hotel referensi mengikuti kota dan memiliki sumber harga serta atribusi foto', () => {
  assert.deepEqual(publishedHotels('Jakarta'), []);
  const hotels = publishedHotels('Kota Yogyakarta');
  assert.equal(hotels.length, 2);
  assert.ok(hotels.every(({ url, bookingUrl, imagePage, author, licenseUrl }) => url && bookingUrl && imagePage && author && licenseUrl));
});
