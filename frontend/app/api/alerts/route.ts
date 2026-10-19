import { NextRequest, NextResponse } from 'next/server';
import { proxyToBackend } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

export async function GET(request: NextRequest) {
  const result = await proxyToBackend('/api/alerts', {
    method: 'GET',
    search: request.nextUrl.search,
  });

  return NextResponse.json(result.body, { status: result.status });
}
