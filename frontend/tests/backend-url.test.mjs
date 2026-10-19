import test from 'node:test';
import assert from 'node:assert/strict';

import {
  DEFAULT_BACKEND_BASE_URL,
  buildBackendUrl,
  proxyToBackend,
  resolveBackendBaseUrl,
} from '../app/lib/backend.ts';

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

test('resolveBackendBaseUrl: memakai default saat BACKEND_URL tidak disetel', () => {
  assert.equal(resolveBackendBaseUrl({}), DEFAULT_BACKEND_BASE_URL);
  assert.equal(resolveBackendBaseUrl({ BACKEND_URL: '' }), DEFAULT_BACKEND_BASE_URL);
  assert.equal(resolveBackendBaseUrl({ BACKEND_URL: '   ' }), DEFAULT_BACKEND_BASE_URL);
  assert.equal(DEFAULT_BACKEND_BASE_URL, 'http://127.0.0.1:8000');
});

test('resolveBackendBaseUrl: memakai BACKEND_URL dan memotong slash berlebih', () => {
  assert.equal(
    resolveBackendBaseUrl({ BACKEND_URL: 'http://backend:8000' }),
    'http://backend:8000'
  );
  assert.equal(
    resolveBackendBaseUrl({ BACKEND_URL: '  http://backend:8000/  ' }),
    'http://backend:8000'
  );
  assert.equal(
    resolveBackendBaseUrl({ BACKEND_URL: 'http://backend:8000///' }),
    'http://backend:8000'
  );
});

test('buildBackendUrl: menyatukan base dan path tanpa slash ganda', () => {
  const env = { BACKEND_URL: 'http://backend:8000' };
  assert.equal(buildBackendUrl('/api/search', env), 'http://backend:8000/api/search');
  assert.equal(buildBackendUrl('api/search', env), 'http://backend:8000/api/search');
  assert.equal(buildBackendUrl('/api/watchlist', {}), `${DEFAULT_BACKEND_BASE_URL}/api/watchlist`);
});

test('proxyToBackend: meneruskan URL, method, header, body, status, dan body respons', async () => {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse({ success: true, trains: [{ price: 200000 }] });
  };

  const result = await proxyToBackend('/api/search', {
    method: 'POST',
    body: { origin: 'Jakarta', destination: 'Yogyakarta' },
    env: { BACKEND_URL: 'http://backend:8000' },
    fetchImpl,
  });

  assert.equal(calls.length, 1, 'harus tepat satu request ke backend');
  assert.equal(calls[0].url, 'http://backend:8000/api/search');
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['Content-Type'], 'application/json');
  assert.deepEqual(JSON.parse(calls[0].init.body), {
    origin: 'Jakarta',
    destination: 'Yogyakarta',
  });

  assert.equal(result.status, 200);
  assert.deepEqual(result.body, { success: true, trains: [{ price: 200000 }] });
});

test('proxyToBackend: meneruskan query string backend', async () => {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse({ items: [] });
  };

  await proxyToBackend('/api/watchlist', { search: '?limit=5', fetchImpl });

  assert.equal(calls[0].url, `${DEFAULT_BACKEND_BASE_URL}/api/watchlist?limit=5`);
});

test('proxyToBackend: error backend (4xx/5xx) diteruskan apa adanya, tidak dilempar', async () => {
  const fetchImpl = async () =>
    jsonResponse({ detail: 'Parameter destination wajib diisi.' }, 400);

  const result = await proxyToBackend('/api/search', { fetchImpl });

  assert.equal(result.status, 400);
  assert.deepEqual(result.body, { detail: 'Parameter destination wajib diisi.' });
});

test('proxyToBackend: backend tidak terjangkau menjadi 502 { success: false }', async () => {
  const fetchImpl = async () => {
    throw new TypeError('fetch failed');
  };

  const result = await proxyToBackend('/api/search', { fetchImpl });

  assert.equal(result.status, 502);
  assert.equal(result.body.success, false);
  assert.match(String(result.body.error), /tidak terjangkau/i);
});

test('proxyToBackend: timeout menjadi 504 { success: false }', async () => {
  const fetchImpl = (url, init) =>
    new Promise((resolve, reject) => {
      init.signal.addEventListener('abort', () => {
        const err = new Error('This operation was aborted');
        err.name = 'AbortError';
        reject(err);
      });
    });

  const result = await proxyToBackend('/api/itinerary/generate', {
    fetchImpl,
    timeoutMs: 20,
  });

  assert.equal(result.status, 504);
  assert.equal(result.body.success, false);
  assert.match(String(result.body.error), /terlalu lama/i);
});

test('proxyToBackend: respons non-JSON dari backend tidak membuat crash', async () => {
  const fetchImpl = async () =>
    new Response('<html>502 Bad Gateway</html>', { status: 502 });

  const result = await proxyToBackend('/api/search', { fetchImpl });

  assert.equal(result.status, 502);
  assert.equal(result.body.success, false);
  assert.match(String(result.body.error), /502 Bad Gateway/);
});
