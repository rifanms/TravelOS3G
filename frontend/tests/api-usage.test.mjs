import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP_DIR = fileURLToPath(new URL('../app', import.meta.url));
const FRONTEND_DIR = fileURLToPath(new URL('..', import.meta.url));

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

const allFiles = walk(APP_DIR);
const sourceFiles = allFiles.filter((f) => /\.(ts|tsx)$/.test(f));
const pageFiles = sourceFiles.filter((f) => relativeToApp(f).endsWith('page.tsx'));
const routeFiles = sourceFiles.filter(
  (f) => relativeToApp(f).startsWith('api/') && f.endsWith('route.ts')
);

function read(path) {
  return readFileSync(path, 'utf8');
}

test('tidak ada URL backend yang di-hardcode di seluruh app (kecuali default terpusat)', () => {
  const offenders = sourceFiles
    .filter((f) => relativeToApp(f) !== 'lib/backend.ts')
    .filter((f) => /localhost:8000|127\.0\.0\.1:8000/.test(read(f)))
    .map(relativeToApp);

  assert.deepEqual(offenders, [], `URL backend hardcoded di: ${offenders.join(', ')}`);
});

test('semua halaman hanya memanggil endpoint relatif (tidak langsung ke backend)', () => {
  const offenders = pageFiles
    .filter((f) => /fetch\(\s*['"`]https?:\/\//.test(read(f)))
    .map(relativeToApp);

  assert.deepEqual(offenders, [], `fetch URL absolut di halaman: ${offenders.join(', ')}`);
});

test('/search tidak mengirim dua request untuk satu pencarian', () => {
  const searchPage = pageFiles.find((f) => relativeToApp(f) === 'search/page.tsx');
  assert.ok(searchPage, 'search/page.tsx tidak ditemukan');

  const source = read(searchPage);
  const fetchCount = (source.match(/fetch\(/g) || []).length;
  assert.equal(fetchCount, 1, `search/page.tsx memanggil fetch ${fetchCount} kali`);

  assert.ok(
    !source.includes('localhost:8000'),
    'search/page.tsx tidak boleh punya fallback langsung ke backend'
  );
});

test('semua route handler memakai modul konfigurasi backend terpusat', () => {
  assert.ok(routeFiles.length >= 7, `hanya ditemukan ${routeFiles.length} route handler`);

  const offenders = routeFiles
    .filter((f) => !read(f).includes('@/app/lib/backend'))
    .map(relativeToApp);

  assert.deepEqual(offenders, [], `route handler tanpa konfigurasi terpusat: ${offenders.join(', ')}`);
});

test('BACKEND_URL hanya dibaca dari satu modul sisi server', () => {
  const readers = sourceFiles
    .filter((f) => /process\.env\.BACKEND_URL|env\.BACKEND_URL/.test(read(f)))
    .map(relativeToApp);

  assert.deepEqual(readers, ['lib/backend.ts']);
});

test('tidak ada NEXT_PUBLIC_ yang dipakai untuk konfigurasi backend', () => {
  const dockerCompose = fileURLToPath(new URL('../../docker-compose.yml', import.meta.url));
  const scanFiles = [
    ...sourceFiles,
    join(FRONTEND_DIR, 'package.json'),
    join(FRONTEND_DIR, 'next.config.ts'),
    dockerCompose,
  ];

  const offenders = scanFiles
    .filter((f) => /NEXT_PUBLIC_API_URL/.test(read(f)))
    .map(posix);

  assert.deepEqual(offenders, [], `NEXT_PUBLIC_API_URL masih dipakai di: ${offenders.join(', ')}`);
});
