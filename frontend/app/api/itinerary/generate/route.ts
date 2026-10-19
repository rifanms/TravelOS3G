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

  // Generasi itinerary (Ollama) bisa lebih lambat dari pencarian tiket.
  const result = await proxyToBackend('/api/itinerary/generate', {
    method: 'POST',
    body,
    search: request.nextUrl.search,
    timeoutMs: 180000,
  });

  return NextResponse.json(result.body, { status: result.status });
}
