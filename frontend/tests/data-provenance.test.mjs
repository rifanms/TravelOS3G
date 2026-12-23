import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  searchValidTrains,
  sanitizeAndValidateTrainList,
  SIMULATION_PROVENANCE,
} from '../app/lib/trainValidator.ts';

const APP_DIR = fileURLToPath(new URL('../app', import.meta.url));

function walk(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

function posix(path) {
  return path.replaceAll('\\', '/');
}

function relativeToApp(path) {
  return posix(path).replace(posix(APP_DIR).replace(/\/$/, ''), '').replace(/^\//, '');
}

const sourceFiles = walk(APP_DIR).filter((f) => /\.(ts|tsx)$/.test(f));

function read(path) {
  return readFileSync(path, 'utf8');
}

function file(relative) {
  return readFileSync(join(APP_DIR, relative), 'utf8');
}

const SIMULATION_SOURCES = ['local_catalog', 'nextjs_local_engine', 'offline_cache'];

function assertSimulated(item, context) {
  assert.equal(item.is_simulated, true, `${context}: is_simulated harus true`);
  assert.equal(item.source_verified, false, `${context}: source_verified harus false`);
  assert.ok(
    SIMULATION_SOURCES.includes(item.data_source),
    `${context}: data_source ${item.data_source} bukan sumber simulasi`
  );
  assert.notEqual(item.data_source, 'live_external', `${context}: tidak boleh berlabel live`);
}

test('katalog lokal frontend ditandai sebagai simulasi', () => {
  const trains = searchValidTrains('Jakarta', 'Yogyakarta');
  assert.ok(trains.length > 0, 'harus ada opsi kereta katalog');

  for (const t of trains) {
    assertSimulated(t, 'searchValidTrains');
    assert.equal(t.data_source, SIMULATION_PROVENANCE.data_source);
  }
});

test('sanitize tidak melabeli data mentah sebagai live tanpa verifikasi', () => {
  const raw = [
    {
      train_name: 'KA Taksaka',
      price: 480000,
      departure_time: '09:20',
      arrival_time: '15:30',
      source: 'KAI Access',
    },
  ];

  const validated = sanitizeAndValidateTrainList(raw, 'Jakarta', 'Yogyakarta');
  assert.ok(validated.length > 0);

  for (const t of validated) {
    assertSimulated(t, 'sanitizeAndValidateTrainList');
  }
});

test('sanitize tidak menciptakan harga perbandingan platform karangan', () => {
  const raw = [
    {
      train_name: 'KA Taksaka',
      price: 480000,
      departure_time: '09:20',
      arrival_time: '15:30',
    },
  ];

  const validated = sanitizeAndValidateTrainList(raw, 'Jakarta', 'Yogyakarta');
  assert.ok(validated.length > 0);

  for (const t of validated) {
    assert.equal(
      t.platform_comparison,
      undefined,
      'platform_comparison tidak boleh dibuat-buat bila tidak ada di data sumber'
    );
  }
});

test('sanitize tidak menciptakan jumlah kursi karangan', () => {
  const raw = [
    {
      train_name: 'KA Taksaka',
      price: 480000,
      departure_time: '09:20',
      arrival_time: '15:30',
    },
  ];

  const validated = sanitizeAndValidateTrainList(raw, 'Jakarta', 'Yogyakarta');
  assert.ok(validated.length > 0);

  for (const t of validated) {
    assert.equal(
      t.available_seats,
      undefined,
      'available_seats tidak boleh diisi angka karangan bila tidak ada di data sumber'
    );
  }
});

test('data mentah dengan source_verified true dipertahankan (jalur live)', () => {
  const raw = [
    {
      train_name: 'KA Taksaka',
      price: 480000,
      departure_time: '09:20',
      arrival_time: '15:30',
      data_source: 'live_external',
      is_simulated: false,
      source_verified: true,
      available_seats: 12,
      platform_comparison: { kai_access: 480000 },
    },
  ];

  const validated = sanitizeAndValidateTrainList(raw, 'Jakarta', 'Yogyakarta');
  assert.ok(validated.length > 0);

  for (const t of validated) {
    assert.equal(t.data_source, 'live_external');
    assert.equal(t.is_simulated, false);
    assert.equal(t.source_verified, true);
    assert.equal(t.available_seats, 12);
    assert.deepEqual(t.platform_comparison, { kai_access: 480000 });
  }
});

test('route handler tidak lagi memakai label fastapi_backend_verified', () => {
  const route = file('api/tickets/search/route.ts');
  assert.ok(
    !route.includes('fastapi_backend_verified'),
    'label fastapi_backend_verified menyesatkan: backend juga memakai katalog lokal'
  );
  assert.ok(route.includes('data_source_note'));
  assert.ok(route.includes('is_simulated'));
});

test('route handler menurunkan verifikasi dari backend, bukan mengklaim sendiri', () => {
  const route = file('api/tickets/search/route.ts');
  assert.ok(
    route.includes('backendData?.source_verified === true'),
    'source_verified harus diambil dari backend, bukan di-set true secara lokal'
  );
  assert.ok(
    !/source_verified:\s*true/.test(route),
    'route tidak boleh menyetel source_verified true secara hardcoded'
  );
});

test('tidak ada endpoint/UI yang menyetel data_source live secara hardcoded', () => {
  const offenders = sourceFiles
    .filter((f) => /data_source:\s*['"]live(_external)?['"]/.test(read(f)))
    .map(relativeToApp);

  assert.deepEqual(offenders, [], `data_source live hardcoded di: ${offenders.join(', ')}`);
});

test('UI menampilkan status sumber data dengan jelas', () => {
  const priceCard = file('components/PriceCard.tsx');
  assert.ok(priceCard.includes("'SIMULASI'"), 'PriceCard harus menampilkan badge SIMULASI');
  assert.ok(
    priceCard.includes('HARGA INDIKATIF'),
    'PriceCard harus membedakan harga provider yang bersifat indikatif'
  );
  assert.ok(
    priceCard.includes('DARI PROVIDER'),
    'PriceCard harus menandai data yang benar-benar berasal dari provider'
  );
  assert.ok(
    priceCard.includes('BELUM TERVERIFIKASI'),
    'PriceCard harus menandai harga tanpa penanda sumber terverifikasi'
  );
  assert.ok(
    !priceCard.includes("'DATA LIVE TERVERIFIKASI'"),
    'PriceCard tidak boleh mengklaim "LIVE" untuk harga cache/indikatif'
  );
  assert.ok(
    !priceCard.includes("|| '4.8'"),
    'PriceCard tidak boleh mengarang rating default'
  );
  assert.ok(
    priceCard.includes('Travel OS tidak memesan tiket'),
    'PriceCard harus menjelaskan Travel OS tidak memesan tiket'
  );

  const results = file('results/page.tsx');
  assert.ok(
    results.includes('Data simulasi.'),
    'Hasil dari data simulasi tetap diberi label di ringkasan pencarian'
  );

  const monitor = file('monitor/page.tsx');
  assert.ok(
    !monitor.includes('katalog lokal Travel OS'),
    'Halaman monitor tidak boleh mengklaim harga dari katalog lokal (sudah tidak dipakai)'
  );
  assert.ok(
    monitor.includes('PERHATIAN'),
    'Halaman monitor harus menjelaskan bahwa harga bukan pemantauan OTA langsung'
  );

  const itinerary = file('itinerary/page.tsx');
  assert.ok(
    itinerary.includes('Data tempat: OpenStreetMap'),
    'Halaman itinerary harus menyatakan sumber data tempat (OpenStreetMap)'
  );
  assert.ok(
    itinerary.includes('itinerarySource'),
    'Halaman itinerary harus menerima penanda sumber narasi (itinerary_source) dari backend'
  );
  assert.ok(
    !itinerary.includes("|| '4.8'"),
    'Halaman itinerary tidak boleh mengarang rating default'
  );
  assert.ok(
    !itinerary.includes("|| 'Gratis'"),
    'Halaman itinerary tidak boleh mengarang HTM "Gratis"'
  );
  assert.ok(
    !itinerary.includes("|| 'Terjangkau'"),
    'Halaman itinerary tidak boleh mengarang kisaran harga'
  );
  assert.ok(
    !itinerary.includes('estimasi simulasi'),
    'Halaman itinerary tidak boleh lagi memakai label estimasi simulasi katalog lokal'
  );
});

test('komponen itinerary mati berisi data karangan sudah dihapus', () => {
  const appFiles = sourceFiles.map(relativeToApp);
  assert.ok(
    !appFiles.includes('components/VisualItineraryDisplay.tsx'),
    'VisualItineraryDisplay (fallback foto stok + harga karangan) harus dihapus'
  );
});

test('tidak ada klaim realtime / pemeriksaan OTA yang menyesatkan', () => {
  const home = file('page.tsx');
  assert.ok(
    !home.includes('secara realtime'),
    'halaman utama tidak boleh menjanjikan data realtime'
  );

  const search = file('search/page.tsx');
  assert.ok(
    !search.includes('Memeriksa KAI Access'),
    'halaman pencarian tidak boleh mengklaim memeriksa OTA'
  );
});

test('sanitize mengembalikan daftar kosong bila backend tidak mengirim tiket (tanpa fabrikasi)', () => {
  assert.deepEqual(sanitizeAndValidateTrainList([], 'Jakarta', 'Yogyakarta'), []);
  assert.deepEqual(sanitizeAndValidateTrainList(null, 'Jakarta', 'Yogyakarta'), []);
  assert.deepEqual(sanitizeAndValidateTrainList(undefined, 'Jakarta', 'Yogyakarta'), []);
});

test('sanitize tidak mengarang harga default bila harga tidak diketahui', () => {
  const raw = [
    {
      train_name: 'KA Taksaka',
      departure_time: '09:20',
      arrival_time: '15:30',
    },
  ];

  const validated = sanitizeAndValidateTrainList(raw, 'Jakarta', 'Yogyakarta');
  assert.deepEqual(
    validated,
    [],
    'tanpa harga, tiket tidak boleh ditampilkan dengan harga karangan'
  );
});

test('route handler tidak lagi memakai mesin katalog lokal sebagai fallback', () => {
  const route = file('api/tickets/search/route.ts');
  assert.ok(!route.includes('searchValidTrains'), 'route tidak boleh memakai searchValidTrains');
  assert.ok(
    !route.includes('generateDomesticFlights'),
    'route tidak boleh memakai generateDomesticFlights'
  );
  assert.ok(
    !route.includes('LOCAL_ENGINE_SOURCE'),
    'tidak boleh ada engine lokal yang mengarang tiket'
  );
});

test('route handler meneruskan tautan resmi & status provider dari backend', () => {
  const route = file('api/tickets/search/route.ts');
  assert.ok(route.includes('booking_links'), 'route harus meneruskan booking_links');
  assert.ok(route.includes('providers_status'), 'route harus meneruskan providers_status');
  assert.ok(
    route.includes('places'),
    'route harus meneruskan status sumber tempat (places) agar UI jujur'
  );
  assert.ok(
    route.includes('backend_unreachable'),
    'backend offline harus ditandai eksplisit, bukan diisi data karangan'
  );
});

test('halaman hasil menampilkan pesan ringkas dan tautan resmi ketika tarif kosong', () => {
  const results = file('results/page.tsx');
  assert.ok(
    results.includes('Belum ada tarif untuk rute dan moda ini.'),
    'hasil kosong harus memiliki pesan ringkas'
  );
  assert.ok(!results.includes('Tidak ada provider tiket live yang aktif'));
  assert.ok(
    results.includes('booking_links'),
    'halaman hasil harus menampilkan tautan pencarian resmi'
  );
});

test('itinerary jujur soal jam buka (tidak menyembunyikan, tidak mengarang)', () => {
  const itinerary = file('itinerary/page.tsx');

  assert.ok(
    itinerary.includes('unscheduledPlaces'),
    'halaman itinerary harus menampilkan tempat yang dilewatkan karena jam buka'
  );
  assert.ok(
    itinerary.includes('Jam buka belum diketahui'),
    'jam buka yang tidak tersedia harus dinyatakan belum diketahui, bukan dikarang'
  );
  assert.ok(
    !itinerary.includes("|| 'Buka 24 jam'") && !itinerary.includes("|| 'Buka'"),
    'tidak boleh mengarang klaim jam buka'
  );
});

test('foto Google dialihkan lewat backend, bukan URL yang memuat API key', () => {
  const offenders = sourceFiles.filter((f) =>
    /places\.googleapis\.com[^"']*key=/.test(read(f))
  );
  assert.deepEqual(
    offenders.map(relativeToApp),
    [],
    'URL foto Google (dengan API key) tidak boleh dirender/ disusun di frontend'
  );
});

test('proxy foto meneruskan byte gambar apa adanya & tidak menyentuh kunci rahasia', () => {
  const route = file('api/places/photo/route.ts');
  assert.ok(
    route.includes("buildBackendUrl('/api/places/photo')"),
    'route proxy harus memanggil endpoint foto backend'
  );
  assert.ok(
    route.includes('arrayBuffer()'),
    'route proxy harus meneruskan byte gambar (bukan parse JSON)'
  );
  assert.ok(
    !/GOOGLE_PLACES_API_KEY|TRAVELPAYOUTS_TOKEN/.test(route),
    'frontend tidak boleh menyentuh kunci rahasia (hanya server backend yang tahu)'
  );
});

