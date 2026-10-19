import { NextRequest, NextResponse } from 'next/server';
import { buildBackendUrl } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

/**
 * Proxy foto tempat (khusus sumber yang perlu kredensial, mis. Google Places).
 *
 * Foto Google TIDAK boleh dirender langsung di browser karena URL aslinya
 * memuat API key. Backend menyajikan foto di `/api/places/photo`; handler ini
 * meneruskan byte gambar apa adanya (tidak diparse sebagai JSON).
 */
export async function GET(request: NextRequest) {
  const key = request.nextUrl.searchParams.get('key');
  if (!key) {
    return NextResponse.json(
      { success: false, error: 'Parameter key wajib diisi.' },
      { status: 400 }
    );
  }

  const url = `${buildBackendUrl('/api/places/photo')}?key=${encodeURIComponent(key)}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20000);

  try {
    const res = await fetch(url, { signal: controller.signal });
    if (!res.ok) {
      return NextResponse.json(
        { success: false, error: 'Foto tidak tersedia.' },
        { status: res.status }
      );
    }

    const buffer = await res.arrayBuffer();
    return new NextResponse(buffer, {
      status: 200,
      headers: {
        'Content-Type': res.headers.get('content-type') || 'image/jpeg',
        'Cache-Control': 'public, max-age=86400',
      },
    });
  } catch {
    return NextResponse.json(
      { success: false, error: 'Backend tidak terjangkau.' },
      { status: 502 }
    );
  } finally {
    clearTimeout(timer);
  }
}
