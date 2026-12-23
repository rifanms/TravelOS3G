import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP_DIR = fileURLToPath(new URL('../app', import.meta.url));

function file(relative) {
  return readFileSync(join(APP_DIR, relative), 'utf8');
}

test('form pencarian tidak mengisi kota asal/tujuan secara otomatis', () => {
  const form = file('components/SearchForm.tsx');
  assert.ok(
    form.includes("origin: initialValues?.origin || ''"),
    'kota asal harus kosong bila tidak ada nilai awal',
  );
  assert.ok(
    form.includes("destination: initialValues?.destination || ''"),
    'kota tujuan harus kosong bila tidak ada nilai awal',
  );
  assert.ok(
    !/origin:\s*initialValues\?\.origin\s*\|\|\s*'Jakarta'/.test(form),
    'jangan default ke Jakarta',
  );
  assert.ok(
    !/destination:\s*initialValues\?\.destination\s*\|\|\s*'Yogyakarta'/.test(form),
    'jangan default ke Yogyakarta',
  );
});

test('widget pencarian cepat di beranda mulai dari kolom kota yang kosong', () => {
  const home = file('page.tsx');
  assert.ok(home.includes("const [quickOrigin, setQuickOrigin] = useState('')"), 'kota asal beranda harus kosong');
  assert.ok(home.includes("const [quickDest, setQuickDest] = useState('')"), 'kota tujuan beranda harus kosong');
  assert.ok(!home.includes("useState('Jakarta')"), 'jangan default ke Jakarta');
  assert.ok(!home.includes("useState('Yogyakarta')"), 'jangan default ke Yogyakarta');
  assert.ok(!home.includes("quickOrigin || 'Jakarta'"), 'jangan fallback ke Jakarta saat mencari');
});
