import { NextRequest, NextResponse } from 'next/server';
import { proxyToBackend } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

export async function GET(request: NextRequest) {
  const result = await proxyToBackend('/api/watchlist', {
    method: 'GET',
    search: request.nextUrl.search,
  });

  return NextResponse.json(result.body, { status: result.status });
}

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

  const result = await proxyToBackend('/api/watchlist', {
    method: 'POST',
    body,
    search: request.nextUrl.search,
  });

  return NextResponse.json(result.body, { status: result.status });
}
