import { NextRequest, NextResponse } from 'next/server';
import { sanitizeAndValidateTrainList } from '@/app/lib/trainValidator';
import { buildBackendUrl } from '@/app/lib/backend';

export const dynamic = 'force-dynamic';

// Tanggal hari ini menurut zona waktu Indonesia (server bisa berjalan di UTC).
function todayInJakarta(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date());
}

// Penanda asal data. Route handler ini TIDAK mengarang harga/jadwal tiket.
// Bila tidak ada provider live, hasilnya kosong + tautan resmi (booking_links).
const NO_LIVE_PROVIDER_NOTE =
  'Tidak ada provider tiket live yang aktif. Travel OS tidak menampilkan harga simulasi — gunakan tautan pencarian resmi untuk memeriksa harga terkini.';
const BACKEND_UNREACHABLE_NOTE =
  'Backend Travel OS tidak terjangkau, jadi tidak ada data tiket yang ditampilkan (bukan simulasi). Pastikan server backend berjalan.';

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const origin = searchParams.get('origin') || 'Jakarta';
  const destination = searchParams.get('destination') || '';
  const fallbackDate = todayInJakarta();
  const dateFrom =
    searchParams.get('dateFrom') || searchParams.get('date') || fallbackDate;
  const dateTo = searchParams.get('dateTo') || dateFrom;
  const transportType = searchParams.get('transportType') || 'all';

  return handleTicketSearch(origin, destination, dateFrom, dateTo, transportType);
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const origin = body.origin || 'Jakarta';
    const destination = body.destination || '';
    const fallbackDate = todayInJakarta();
    const dateFrom = body.dateFrom || body.date || fallbackDate;
    const dateTo = body.dateTo || dateFrom;
    const transportType = body.transportType || 'all';

    return handleTicketSearch(origin, destination, dateFrom, dateTo, transportType);
  } catch {
    return NextResponse.json(
      { success: false, error: 'Invalid JSON body in request' },
      { status: 400 }
    );
  }
}

async function handleTicketSearch(
  origin: string,
  destination: string,
  dateFrom: string,
  dateTo: string,
  transportType: string
) {
  if (!destination) {
    return NextResponse.json(
      { success: false, error: 'Parameter destination wajib diisi' },
      { status: 400 }
    );
  }

  let backendData: any = null;
  let backendOk = false;

  // 1. Panggil backend FastAPI (URL dari BACKEND_URL di sisi server).
  //    Timeout harus lebih longgar daripada backend: pencarian tiket +
  //    pengambilan tempat OSM pertama kali bisa butuh 20-40 detik.
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000);

    const res = await fetch(buildBackendUrl('/api/search'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        origin,
        destination,
        dateFrom,
        dateTo,
        transportType,
      }),
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (res.ok) {
      backendData = await res.json();
      backendOk = true;
    }
  } catch {
    // Backend offline / timeout. TIDAK ada fallback lokal yang mengarang data.
    backendOk = false;
  }

  const sourceVerified = backendOk && backendData?.source_verified === true;
  const dataSource = backendOk
    ? backendData?.data_source || 'no_live_provider'
    : 'backend_unreachable';

  // 2. Kereta: HANYA dari backend. Tanpa data backend -> daftar kosong.
  let validatedTrains: any[] = [];
  if (
    (transportType === 'all' || transportType === 'train') &&
    backendOk &&
    Array.isArray(backendData?.trains) &&
    backendData.trains.length > 0
  ) {
    validatedTrains = sanitizeAndValidateTrainList(
      backendData.trains,
      origin,
      destination
    );
  }

  // 3. Pesawat: HANYA dari backend. Tanpa data backend -> daftar kosong.
  let validatedFlights: any[] = [];
  if (
    (transportType === 'all' || transportType === 'flight') &&
    backendOk &&
    Array.isArray(backendData?.flights)
  ) {
    validatedFlights = backendData.flights;
  }

  // 4. Gabungkan dan urutkan berdasarkan harga.
  const allTransports: any[] = [...validatedTrains, ...validatedFlights];
  allTransports.sort((a, b) => (a.price || 0) - (b.price || 0));

  if (allTransports.length > 0) {
    const minOverall = allTransports[0].price;
    allTransports.forEach((item) => {
      item.is_cheapest = item.price === minOverall;
      item.savings_vs_this = item.price - minOverall;
    });
  }

  const cheapestTrain = allTransports.find(
    (t) => t.transport_category === 'kereta'
  );
  const cheapestFlight = allTransports.find(
    (f) => f.transport_category === 'pesawat'
  );

  const comparisonSummary = {
    cheapest_overall: allTransports[0] || null,
    cheapest_train: cheapestTrain || null,
    cheapest_flight: cheapestFlight || null,
    price_difference:
      cheapestFlight && cheapestTrain
        ? cheapestFlight.price - cheapestTrain.price
        : 0,
    has_train: validatedTrains.length > 0,
    has_flight: validatedFlights.length > 0,
  };

  const dataSourceNote = sourceVerified
    ? undefined
    : backendOk
      ? backendData?.data_source_note || NO_LIVE_PROVIDER_NOTE
      : BACKEND_UNREACHABLE_NOTE;

  return NextResponse.json({
    success: true,
    fallback: !sourceVerified,
    live: sourceVerified,
    data_source: dataSource,
    is_simulated: false,
    source_verified: sourceVerified,
    data_source_note: dataSourceNote,
    providers_status: backendData?.providers_status || [],
    booking_links: backendData?.booking_links || [],
    // Tautan hotel resmi (tanpa harga): API harga hotel sudah tidak ada.
    hotel_booking_links: backendData?.hotel_booking_links || [],
    hotel_note: backendData?.hotel_note ?? null,
    origin,
    destination,
    date: dateFrom,
    dateFrom,
    dateTo,
    transportType,
    trains: validatedTrains,
    flights: validatedFlights,
    transports: allTransports,
    comparison_summary: comparisonSummary,
    hotels: backendData?.hotels || [],
    lodging: backendData?.lodging || [],
    attractions: backendData?.attractions || [],
    culinary: backendData?.culinary || [],
    venues: backendData?.venues || [],
    venues_data_source: backendData?.venues_data_source ?? null,
    // Status sumber TEMPAT (OpenStreetMap) diteruskan apa adanya agar UI bisa
    // menampilkan "sedang diambil" alih-alih seolah tidak ada data.
    places: backendData?.places ?? null,
  });
}
