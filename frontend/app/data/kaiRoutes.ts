/**
 * Basis Data Resmi Rute & Jadwal Kereta Api Indonesia (KAI)
 * Memetakan rute otentik di Pulau Jawa: relasi stasiun asal, stasiun tujuan,
 * stasiun singgah (calling points), kelas armada, dan rentang tarif resmi (IDR).
 */

export interface StationInfo {
  code: string;
  name: string;
  city: string;
}

export type TrainClassType = 
  | 'Ekonomi'
  | 'Ekonomi Premium'
  | 'Ekonomi New Generation'
  | 'Bisnis'
  | 'Eksekutif'
  | 'Eksekutif Luxury'
  | 'Compartment Suite'
  | 'Premium Economy (Whoosh)'
  | 'Business Class (Whoosh)'
  | 'First Class (Whoosh)';

export interface TrainClassOption {
  className: TrainClassType;
  basePrice: number;
  otaPrices: {
    kaiAccess: number;
    tiketCom: number;
    traveloka: number;
  };
  seatLayout: string;
}

export interface KAIRoute {
  trainNumber: string;
  trainName: string;
  originStation: StationInfo;
  destinationStation: StationInfo;
  intermediateStations: StationInfo[];
  departureTime: string;
  arrivalTime: string;
  duration: string;
  corridor: string; // e.g. 'jakarta-malang', 'jakarta-yogyakarta'
  classes: TrainClassOption[];
  operatingDays: string[];
}

// Koleksi Stasiun Utama KAI di Pulau Jawa
export const STATIONS: Record<string, StationInfo> = {
  // Jakarta
  GMR: { code: 'GMR', name: 'Stasiun Gambir', city: 'Jakarta' },
  PSE: { code: 'PSE', name: 'Stasiun Pasar Senen', city: 'Jakarta' },
  HLP: { code: 'HLP', name: 'Stasiun Halim KCIC', city: 'Jakarta' },
  JNG: { code: 'JNG', name: 'Stasiun Jatinegara', city: 'Jakarta' },

  // Bandung & Jawa Barat
  BD: { code: 'BD', name: 'Stasiun Bandung', city: 'Bandung' },
  KAC: { code: 'KAC', name: 'Stasiun Kiaracondong', city: 'Bandung' },
  PDL: { code: 'PDL', name: 'Stasiun Padalarang KCIC', city: 'Bandung Barat' },
  TCC: { code: 'TCC', name: 'Stasiun Tegalluar Summarecon', city: 'Bandung' },
  CN: { code: 'CN', name: 'Stasiun Cirebon', city: 'Cirebon' },
  CNP: { code: 'CNP', name: 'Stasiun Cirebon Prujakan', city: 'Cirebon' },

  // Jawa Tengah & DIY
  TG: { code: 'TG', name: 'Stasiun Tegal', city: 'Tegal' },
  PK: { code: 'PK', name: 'Stasiun Pekalongan', city: 'Pekalongan' },
  SMT: { code: 'SMT', name: 'Stasiun Semarang Tawang Bank Jateng', city: 'Semarang' },
  SMC: { code: 'SMC', name: 'Stasiun Semarang Poncol', city: 'Semarang' },
  PWT: { code: 'PWT', name: 'Stasiun Purwokerto', city: 'Purwokerto' },
  KTA: { code: 'KTA', name: 'Stasiun Kutoarjo', city: 'Purworejo' },
  YK: { code: 'YK', name: 'Stasiun Yogyakarta (Tugu)', city: 'Yogyakarta' },
  LPN: { code: 'LPN', name: 'Stasiun Lempuyangan', city: 'Yogyakarta' },
  SLO: { code: 'SLO', name: 'Stasiun Solo Balapan', city: 'Solo' },
  PWS: { code: 'PWS', name: 'Stasiun Purwosari', city: 'Solo' },

  // Jawa Timur
  MN: { code: 'MN', name: 'Stasiun Madiun', city: 'Madiun' },
  KD: { code: 'KD', name: 'Stasiun Kediri', city: 'Kediri' },
  BL: { code: 'BL', name: 'Stasiun Blitar', city: 'Blitar' },
  SBI: { code: 'SBI', name: 'Stasiun Surabaya Pasarturi', city: 'Surabaya' },
  SGU: { code: 'SGU', name: 'Stasiun Surabaya Gubeng', city: 'Surabaya' },
  WO: { code: 'WO', name: 'Stasiun Wonokromo', city: 'Surabaya' },
  ML: { code: 'ML', name: 'Stasiun Malang (Kotabaru)', city: 'Malang' },
  MLK: { code: 'MLK', name: 'Stasiun Malang Kotalama', city: 'Malang' },
  BW: { code: 'BW', name: 'Stasiun Banyuwangi Kota', city: 'Banyuwangi' },
  KTG: { code: 'KTG', name: 'Stasiun Ketapang', city: 'Banyuwangi' },
};

// Database Resmi Perjalanan Kereta Api KAI
export const KAI_AUTHENTIC_ROUTES: KAIRoute[] = [
  // ==========================================
  // KORIDOR JAKARTA - MALANG
  // (PENTING: Hanya kereta berikut yang melayani rute Jakarta - Malang)
  // ==========================================
  {
    trainNumber: '56',
    trainName: 'KA Gajayana',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.CN, STATIONS.PWT, STATIONS.KTA, STATIONS.YK, STATIONS.SLO, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '18:50',
    arrivalTime: '07:25',
    duration: '12j 35m',
    corridor: 'jakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 620000,
        otaPrices: { kaiAccess: 620000, tiketCom: 615000, traveloka: 625000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Eksekutif Luxury',
        basePrice: 1250000,
        otaPrices: { kaiAccess: 1250000, tiketCom: 1240000, traveloka: 1250000 },
        seatLayout: '1-1 Sleeper Pods'
      }
    ]
  },
  {
    trainNumber: '58',
    trainName: 'KA Brawijaya',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.CN, STATIONS.TG, STATIONS.PK, STATIONS.SMT, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '15:40',
    arrivalTime: '05:00',
    duration: '13j 20m',
    corridor: 'jakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 580000,
        otaPrices: { kaiAccess: 580000, tiketCom: 575000, traveloka: 585000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '282',
    trainName: 'KA Matarmaja',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.CNP, STATIONS.TG, STATIONS.PK, STATIONS.SMC, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '10:45',
    arrivalTime: '02:40',
    duration: '15j 55m',
    corridor: 'jakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi',
        basePrice: 210000,
        otaPrices: { kaiAccess: 210000, tiketCom: 205000, traveloka: 210000 },
        seatLayout: '3-2 Split Bench'
      }
    ]
  },
  {
    trainNumber: '216',
    trainName: 'KA Majapahit',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.CNP, STATIONS.TG, STATIONS.PK, STATIONS.SMT, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '19:20',
    arrivalTime: '10:05',
    duration: '14j 45m',
    corridor: 'jakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi New Generation',
        basePrice: 320000,
        otaPrices: { kaiAccess: 320000, tiketCom: 315000, traveloka: 320000 },
        seatLayout: '2-2 Individual Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '108',
    trainName: 'KA Jayabaya',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.CN, STATIONS.TG, STATIONS.PK, STATIONS.SMT, STATIONS.SBI, STATIONS.SGU, STATIONS.WO],
    departureTime: '17:25',
    arrivalTime: '06:28',
    duration: '13j 03m',
    corridor: 'jakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 560000,
        otaPrices: { kaiAccess: 560000, tiketCom: 550000, traveloka: 565000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Ekonomi New Generation',
        basePrice: 330000,
        otaPrices: { kaiAccess: 330000, tiketCom: 325000, traveloka: 330000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },

  // ==========================================
  // KORIDOR JAKARTA - YOGYAKARTA / SOLO
  // (PENTING: Taksaka, Argo Lawu, Argo Dwipangga HANYA ke Yogya/Solo)
  // ==========================================
  {
    trainNumber: '68',
    trainName: 'KA Taksaka Pagi',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.YK,
    intermediateStations: [STATIONS.CN, STATIONS.PWT, STATIONS.KTA],
    departureTime: '09:20',
    arrivalTime: '15:30',
    duration: '6j 10m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 480000,
        otaPrices: { kaiAccess: 480000, tiketCom: 470000, traveloka: 485000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Eksekutif Luxury',
        basePrice: 1100000,
        otaPrices: { kaiAccess: 1100000, tiketCom: 1090000, traveloka: 1100000 },
        seatLayout: '1-1 Sleeper Pods'
      }
    ]
  },
  {
    trainNumber: '70',
    trainName: 'KA Taksaka Malam',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.YK,
    intermediateStations: [STATIONS.CN, STATIONS.PWT, STATIONS.KTA],
    departureTime: '21:40',
    arrivalTime: '03:50',
    duration: '6j 10m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 500000,
        otaPrices: { kaiAccess: 500000, tiketCom: 490000, traveloka: 505000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '8',
    trainName: 'KA Argo Lawu',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.SLO,
    intermediateStations: [STATIONS.CN, STATIONS.PWT, STATIONS.KTA, STATIONS.YK],
    departureTime: '20:45',
    arrivalTime: '03:30',
    duration: '6j 45m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 530000,
        otaPrices: { kaiAccess: 530000, tiketCom: 520000, traveloka: 535000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Compartment Suite',
        basePrice: 1450000,
        otaPrices: { kaiAccess: 1450000, tiketCom: 1430000, traveloka: 1460000 },
        seatLayout: 'Private Suite Cabin'
      }
    ]
  },
  {
    trainNumber: '10',
    trainName: 'KA Argo Dwipangga',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.SLO,
    intermediateStations: [STATIONS.CN, STATIONS.PWT, STATIONS.KTA, STATIONS.YK],
    departureTime: '08:50',
    arrivalTime: '15:40',
    duration: '6j 50m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 530000,
        otaPrices: { kaiAccess: 530000, tiketCom: 525000, traveloka: 530000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '134',
    trainName: 'KA Fajar Utama Yogyakarta',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.YK,
    intermediateStations: [STATIONS.CNP, STATIONS.PWT, STATIONS.KTA],
    departureTime: '07:00',
    arrivalTime: '14:20',
    duration: '7j 20m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi Premium',
        basePrice: 280000,
        otaPrices: { kaiAccess: 280000, tiketCom: 275000, traveloka: 285000 },
        seatLayout: '2-2 Individual Reclining Seats'
      },
      {
        className: 'Eksekutif',
        basePrice: 420000,
        otaPrices: { kaiAccess: 420000, tiketCom: 410000, traveloka: 425000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '248',
    trainName: 'KA Progo',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.LPN,
    intermediateStations: [STATIONS.CNP, STATIONS.PWT, STATIONS.KTA],
    departureTime: '23:00',
    arrivalTime: '06:50',
    duration: '7j 50m',
    corridor: 'jakarta-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi',
        basePrice: 180000,
        otaPrices: { kaiAccess: 180000, tiketCom: 175000, traveloka: 180000 },
        seatLayout: '2-2 Reclining Seats New Gen'
      }
    ]
  },

  // ==========================================
  // KORIDOR JAKARTA - SURABAYA
  // ==========================================
  {
    trainNumber: '2',
    trainName: 'KA Argo Bromo Anggrek Pagi',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.SBI,
    intermediateStations: [STATIONS.CN, STATIONS.PK, STATIONS.SMT],
    departureTime: '08:20',
    arrivalTime: '16:30',
    duration: '8j 10m',
    corridor: 'jakarta-surabaya',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 650000,
        otaPrices: { kaiAccess: 650000, tiketCom: 640000, traveloka: 655000 },
        seatLayout: '2-2 Ergonomic Executive'
      },
      {
        className: 'Compartment Suite',
        basePrice: 1550000,
        otaPrices: { kaiAccess: 1550000, tiketCom: 1520000, traveloka: 1550000 },
        seatLayout: 'Private Suite Cabin'
      }
    ]
  },
  {
    trainNumber: '62',
    trainName: 'KA Sembrani',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.SBI,
    intermediateStations: [STATIONS.CN, STATIONS.TG, STATIONS.PK, STATIONS.SMT],
    departureTime: '19:30',
    arrivalTime: '04:00',
    duration: '8j 30m',
    corridor: 'jakarta-surabaya',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 590000,
        otaPrices: { kaiAccess: 590000, tiketCom: 580000, traveloka: 595000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Eksekutif Luxury',
        basePrice: 1200000,
        otaPrices: { kaiAccess: 1200000, tiketCom: 1180000, traveloka: 1200000 },
        seatLayout: '1-1 Sleeper Pods'
      }
    ]
  },
  {
    trainNumber: '220',
    trainName: 'KA Kertajaya',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.SBI,
    intermediateStations: [STATIONS.CNP, STATIONS.TG, STATIONS.PK, STATIONS.SMT],
    departureTime: '14:30',
    arrivalTime: '01:05',
    duration: '10j 35m',
    corridor: 'jakarta-surabaya',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi Premium',
        basePrice: 240000,
        otaPrices: { kaiAccess: 240000, tiketCom: 235000, traveloka: 240000 },
        seatLayout: '2-2 Reclining'
      }
    ]
  },
  {
    trainNumber: '236',
    trainName: 'KA Airlangga',
    originStation: STATIONS.PSE,
    destinationStation: STATIONS.SBI,
    intermediateStations: [STATIONS.CNP, STATIONS.TG, STATIONS.PK, STATIONS.SMC],
    departureTime: '11:20',
    arrivalTime: '23:05',
    duration: '11j 45m',
    corridor: 'jakarta-surabaya',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi',
        basePrice: 104000,
        otaPrices: { kaiAccess: 104000, tiketCom: 104000, traveloka: 104000 },
        seatLayout: '3-2 Split Bench'
      }
    ]
  },

  // ==========================================
  // KORIDOR JAKARTA - BANDUNG
  // ==========================================
  {
    trainNumber: 'G1218',
    trainName: 'Whoosh KCIC G1218',
    originStation: STATIONS.HLP,
    destinationStation: STATIONS.PDL,
    intermediateStations: [STATIONS.TCC],
    departureTime: '08:45',
    arrivalTime: '09:30',
    duration: '45m',
    corridor: 'jakarta-bandung',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Premium Economy (Whoosh)',
        basePrice: 250000,
        otaPrices: { kaiAccess: 250000, tiketCom: 250000, traveloka: 250000 },
        seatLayout: '3-2 High-Speed Seating'
      },
      {
        className: 'Business Class (Whoosh)',
        basePrice: 450000,
        otaPrices: { kaiAccess: 450000, tiketCom: 450000, traveloka: 450000 },
        seatLayout: '2-2 Premium Wide Seating'
      },
      {
        className: 'First Class (Whoosh)',
        basePrice: 600000,
        otaPrices: { kaiAccess: 600000, tiketCom: 600000, traveloka: 600000 },
        seatLayout: '1-2 Luxury Leather Seating'
      }
    ]
  },
  {
    trainNumber: '7002',
    trainName: 'KA Argo Parahyangan',
    originStation: STATIONS.GMR,
    destinationStation: STATIONS.BD,
    intermediateStations: [STATIONS.JNG, STATIONS.PDL],
    departureTime: '06:30',
    arrivalTime: '09:15',
    duration: '2j 45m',
    corridor: 'jakarta-bandung',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi New Generation',
        basePrice: 150000,
        otaPrices: { kaiAccess: 150000, tiketCom: 145000, traveloka: 150000 },
        seatLayout: '2-2 Reclining'
      },
      {
        className: 'Eksekutif',
        basePrice: 200000,
        otaPrices: { kaiAccess: 200000, tiketCom: 195000, traveloka: 205000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },

  // ==========================================
  // KORIDOR BANDUNG - MALANG
  // ==========================================
  {
    trainNumber: '122',
    trainName: 'KA Malabar',
    originStation: STATIONS.BD,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.KAC, STATIONS.KTA, STATIONS.YK, STATIONS.SLO, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '09:50',
    arrivalTime: '23:38',
    duration: '13j 48m',
    corridor: 'bandung-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi New Generation',
        basePrice: 290000,
        otaPrices: { kaiAccess: 290000, tiketCom: 285000, traveloka: 290000 },
        seatLayout: '2-2 Reclining'
      },
      {
        className: 'Eksekutif',
        basePrice: 510000,
        otaPrices: { kaiAccess: 510000, tiketCom: 500000, traveloka: 515000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },

  // ==========================================
  // KORIDOR BANDUNG - YOGYAKARTA / SOLO
  // ==========================================
  {
    trainNumber: '92',
    trainName: 'KA Lodaya Pagi',
    originStation: STATIONS.BD,
    destinationStation: STATIONS.SLO,
    intermediateStations: [STATIONS.KAC, STATIONS.KTA, STATIONS.YK],
    departureTime: '06:55',
    arrivalTime: '15:20',
    duration: '8j 25m',
    corridor: 'bandung-yogyakarta',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi Premium',
        basePrice: 250000,
        otaPrices: { kaiAccess: 250000, tiketCom: 245000, traveloka: 250000 },
        seatLayout: '2-2 Reclining'
      },
      {
        className: 'Eksekutif',
        basePrice: 380000,
        otaPrices: { kaiAccess: 380000, tiketCom: 370000, traveloka: 385000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },

  // ==========================================
  // KORIDOR YOGYAKARTA - MALANG
  // ==========================================
  {
    trainNumber: '132',
    trainName: 'KA Kertanegara',
    originStation: STATIONS.YK,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.SLO, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '08:40',
    arrivalTime: '14:58',
    duration: '6j 18m',
    corridor: 'yogyakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi',
        basePrice: 200000,
        otaPrices: { kaiAccess: 200000, tiketCom: 195000, traveloka: 200000 },
        seatLayout: '2-2 Reclining'
      },
      {
        className: 'Eksekutif',
        basePrice: 320000,
        otaPrices: { kaiAccess: 320000, tiketCom: 315000, traveloka: 325000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '154',
    trainName: 'KA Malioboro Ekspres',
    originStation: STATIONS.YK,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.SLO, STATIONS.MN, STATIONS.KD, STATIONS.BL],
    departureTime: '15:20',
    arrivalTime: '21:55',
    duration: '6j 35m',
    corridor: 'yogyakarta-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Ekonomi',
        basePrice: 190000,
        otaPrices: { kaiAccess: 190000, tiketCom: 185000, traveloka: 190000 },
        seatLayout: '2-2 Reclining'
      },
      {
        className: 'Eksekutif',
        basePrice: 310000,
        otaPrices: { kaiAccess: 310000, tiketCom: 305000, traveloka: 315000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },

  // ==========================================
  // KORIDOR SURABAYA - MALANG
  // ==========================================
  {
    trainNumber: '89',
    trainName: 'KA Arjuno Ekspres',
    originStation: STATIONS.SGU,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.WO],
    departureTime: '06:00',
    arrivalTime: '07:55',
    duration: '1j 55m',
    corridor: 'surabaya-malang',
    operatingDays: ['Senin', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 85000,
        otaPrices: { kaiAccess: 85000, tiketCom: 80000, traveloka: 85000 },
        seatLayout: '2-2 Reclining Seats'
      }
    ]
  },
  {
    trainNumber: '107',
    trainName: 'KA Jayabaya (Surabaya - Malang)',
    originStation: STATIONS.SGU,
    destinationStation: STATIONS.ML,
    intermediateStations: [STATIONS.WO],
    departureTime: '04:18',
    arrivalTime: '06:28',
    duration: '2j 10m',
    corridor: 'surabaya-malang',
    operatingDays: ['Setiap Hari'],
    classes: [
      {
        className: 'Eksekutif',
        basePrice: 120000,
        otaPrices: { kaiAccess: 120000, tiketCom: 115000, traveloka: 120000 },
        seatLayout: '2-2 Reclining Seats'
      },
      {
        className: 'Ekonomi New Generation',
        basePrice: 70000,
        otaPrices: { kaiAccess: 70000, tiketCom: 68000, traveloka: 70000 },
        seatLayout: '2-2 Reclining'
      }
    ]
  }
];

// Helper fungsi mapping kota ke stasiun
export function getStationsByCity(city: string): StationInfo[] {
  const normCity = city.toLowerCase().trim();
  return Object.values(STATIONS).filter(s => 
    s.city.toLowerCase().includes(normCity) || normCity.includes(s.city.toLowerCase())
  );
}

// Deteksi koridor berdasarkan kota asal dan tujuan
export function detectCorridor(origin: string, destination: string): string {
  const o = origin.toLowerCase().trim();
  const d = destination.toLowerCase().trim();

  const isJakarta = (s: string) => s.includes('jakarta') || s.includes('gambir') || s.includes('pasar senen') || s.includes('gmr') || s.includes('pse') || s.includes('halim');
  const isMalang = (s: string) => s.includes('malang') || s.includes('kotabaru') || s.includes('ml');
  const isYogya = (s: string) => s.includes('yogyakarta') || s.includes('jogja') || s.includes('solo') || s.includes('tugu') || s.includes('lempuyangan') || s.includes('yk');
  const isSurabaya = (s: string) => s.includes('surabaya') || s.includes('gubeng') || s.includes('pasarturi') || s.includes('sgu') || s.includes('sbi');
  const isBandung = (s: string) => s.includes('bandung') || s.includes('padalarang') || s.includes('tegalluar') || s.includes('bd');
  const isSemarang = (s: string) => s.includes('semarang') || s.includes('tawang') || s.includes('poncol') || s.includes('smt') || s.includes('smc');

  if (isJakarta(o) && isMalang(d)) return 'jakarta-malang';
  if (isMalang(o) && isJakarta(d)) return 'malang-jakarta';
  if (isJakarta(o) && isYogya(d)) return 'jakarta-yogyakarta';
  if (isYogya(o) && isJakarta(d)) return 'yogyakarta-jakarta';
  if (isJakarta(o) && isSurabaya(d)) return 'jakarta-surabaya';
  if (isSurabaya(o) && isJakarta(d)) return 'surabaya-jakarta';
  if (isJakarta(o) && isBandung(d)) return 'jakarta-bandung';
  if (isBandung(o) && isJakarta(d)) return 'bandung-jakarta';
  if (isBandung(o) && isMalang(d)) return 'bandung-malang';
  if (isBandung(o) && isYogya(d)) return 'bandung-yogyakarta';
  if (isYogya(o) && isMalang(d)) return 'yogyakarta-malang';
  if (isSurabaya(o) && isMalang(d)) return 'surabaya-malang';
  if (isJakarta(o) && isSemarang(d)) return 'jakarta-semarang';

  return 'other';
}
