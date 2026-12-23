import assert from 'node:assert/strict';
import test from 'node:test';
import { photoKey, placePhotoSelector } from '../app/lib/result-photos.ts';

const original = 'https://upload.wikimedia.org/wikipedia/commons/a/a0/Rumah_Makan_B.jpg';
const thumb = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a0/Rumah_Makan_B.jpg/330px-Rumah_Makan_B.jpg';

test('original and resized Wikimedia photo use the same identity', () => {
  assert.equal(photoKey(original), photoKey(thumb));
  assert.notEqual(photoKey('/api/places/photo?key=osm:1'), photoKey('/api/places/photo?key=osm:2'));
});

test('a photo shared by different venues is suppressed for every ambiguous card', () => {
  const a = { name: 'Rumah Makan A', image_url: original };
  const b = { name: 'Rumah Makan B', image_url: thumb };
  const c = { name: 'Rumah Makan C', image_url: 'https://example.com/rumah-makan-c.jpg' };
  const photo = placePhotoSelector([a, b, c]);
  assert.equal(photo(a), undefined);
  assert.equal(photo(b), undefined);
  assert.equal(photo(c), c.image_url);
});

test('the same place can have its own image on the itinerary and gallery', () => {
  const place = { name: 'Rumah Makan B', coordinates: '-6.2,106.8', image_url: original };
  const activity = { title: ' Rumah Makan B ', coordinates: '-6.2,106.8', image_url: thumb };
  const photo = placePhotoSelector([place, activity]);
  assert.equal(photo(place), original);
  assert.equal(photo(activity), thumb);
});

test('ResultPhoto has no generic service photo fallback: only the real source is shown', async () => {
  const { readFile } = await import('node:fs/promises');
  const file = new URL('../app/components/ResultPhoto.tsx', import.meta.url);
  const text = await readFile(file, 'utf8');
  // Foto contoh generik untuk kereta/pesawat dihapus: A harus A.
  assert.ok(!text.includes('servicePhotos'), 'service photo map should be gone');
  assert.ok(!text.includes('showServicePhoto'), 'showServicePhoto prop should be gone');
  assert.ok(text.includes("'Foto belum tersedia'"));
});
