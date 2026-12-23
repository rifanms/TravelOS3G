import { NextRequest, NextResponse } from 'next/server';
import { proxyToBackend } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { success: false, error: 'Invalid JSON body in request' },
      { status: 400 }
    );
  }

  const result = await proxyToBackend('/api/search', {
    method: 'POST',
    body,
    search: request.nextUrl.search,
    // Backend boleh menunggu pengambilan tempat OSM (maks. 20 detik) +
    // provider tiket/hotel, jadi jangan potong di 15 detik default.
    timeoutMs: 60000,
  });

  return NextResponse.json(result.body, { status: result.status });
}
