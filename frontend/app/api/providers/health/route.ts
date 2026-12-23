import { NextResponse } from 'next/server';
import { proxyToBackend } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

/**
 * Proxy status kesehatan provider dari backend.
 *
 * Panel UI memakai endpoint ini supaya URL backend tidak pernah diekspos ke
 * browser dan kegagalan backend tampil sebagai pesan jujur (502/504).
 */
export async function GET() {
  const result = await proxyToBackend('/api/providers/health', {
    method: 'GET',
    timeoutMs: 10000,
  });

  return NextResponse.json(result.body, { status: result.status });
}
