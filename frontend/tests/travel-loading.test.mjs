import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP_DIR = fileURLToPath(new URL('../app', import.meta.url));

function file(relative) {
  return readFileSync(join(APP_DIR, relative), 'utf8');
}

test('TravelLoading tersedia untuk mode kereta, pesawat, dan keduanya', () => {
  const component = file('components/TravelLoading.tsx');

  assert.match(component, /export type TravelMode\s*=\s*'all'\s*\|\s*'train'\s*\|\s*'flight'/);
  assert.ok(component.includes('TrainFront'), 'harus memakai ikon kereta');
  assert.ok(component.includes('Building2'), 'harus memakai ikon hotel');
  assert.match(component, /TravelScene = TravelMode \| 'hotel'/);
  assert.ok(component.includes('Plane'), 'harus memakai ikon pesawat');
  assert.ok(component.includes("mode = 'all'"), 'default menampilkan kereta & pesawat');
});

test('TravelLoading dapat diakses (status + aria-live + aria-busy)', () => {
  const component = file('components/TravelLoading.tsx');

  assert.ok(component.includes('role="status"'), 'harus punya role status');
  assert.ok(component.includes('aria-live="polite"'), 'harus mengumumkan status');
  assert.ok(component.includes('aria-busy="true"'), 'harus menandai sedang sibuk');
});

test('globals.css mendefinisikan animasi & menghormati reduced motion', () => {
  const css = file('globals.css');

  for (const className of [
    '.travel-scene',
    '.travel-platform',
    '.travel-dot',
  ]) {
    assert.ok(css.includes(className), `kelas ${className} harus ada`);
  }

  assert.ok(
    css.includes('@media (prefers-reduced-motion: reduce)'),
    'harus ada fallback reduced motion'
  );
});

test('aksi pencarian & itinerary memakai TravelLoading', () => {
  const pages = ['page.tsx', 'search/page.tsx', 'results/page.tsx', 'itinerary/page.tsx'];

  for (const page of pages) {
    const source = file(page);
    assert.ok(
      source.includes("components/TravelLoading") || source.includes("'../components/TravelLoading'"),
      `${page} harus mengimpor TravelLoading`
    );
    assert.ok(source.includes('<TravelLoading'), `${page} harus merender TravelLoading`);
  }
});
