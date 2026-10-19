import { NextRequest, NextResponse } from 'next/server';
import { proxyToBackend } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ item_id: string }> }
) {
  const { item_id } = await params;

  const result = await proxyToBackend(
    `/api/watchlist/${encodeURIComponent(item_id)}`,
    {
      method: 'DELETE',
      search: request.nextUrl.search,
    }
  );

  return NextResponse.json(result.body, { status: result.status });
}
