"""Modul pencari dan agregator tiket transportasi (Kereta Api & Pesawat) di Indonesia dengan pembanding harga termurah."""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Penanda asal data. Tidak ada penyedia tiket eksternal yang terhubung ke
# proyek ini, sehingga seluruh hasil generator di bawah adalah katalog lokal
# (simulasi). Nilai "live_external" + source_verified True HANYA boleh dipakai
# bila pemanggil benar-benar berhasil mengambil data dari penyedia eksternal.
LOCAL_CATALOG_SOURCE = "local_catalog"

LOCAL_CATALOG_PROVENANCE = {
    "data_source": LOCAL_CATALOG_SOURCE,
    "is_simulated": True,
    "source_verified": False,
}

SIMULATION_DATA_NOTE = (
    "Harga, jadwal, nomor penerbangan, dan ketersediaan berasal dari katalog "
    "lokal Travel OS (simulasi), bukan dari penyedia tiket nyata."
)

# Kamus stasiun dan bandara utama di Indonesia
STATION_MAP = {
    "jakarta": [("GMR", "Stasiun Gambir"), ("PSE", "Stasiun Pasar Senen"), ("HLP", "Stasiun Halim KCIC")],
    "bandung": [("BD", "Stasiun Bandung"), ("KAC", "Stasiun Kiaracondong"), ("PDL", "Stasiun Padalarang KCIC")],
    "yogyakarta": [("YK", "Stasiun Yogyakarta (Tugu)"), ("LPN", "Stasiun Lempuyangan")],
    "surabaya": [("SGU", "Stasiun Surabaya Gubeng"), ("SBI", "Stasiun Surabaya Pasarturi")],
    "semarang": [("SMT", "Stasiun Semarang Tawang"), ("SMC", "Stasiun Semarang Poncol")],
    "solo": [("SLO", "Stasiun Solo Balapan"), ("PWS", "Stasiun Purwosari")],
    "surakarta": [("SLO", "Stasiun Solo Balapan"), ("PWS", "Stasiun Purwosari")],
    "malang": [("ML", "Stasiun Malang Kota Baru"), ("MLK", "Stasiun Malang Kota Lama")],
    "cirebon": [("CN", "Stasiun Cirebon"), ("CNP", "Stasiun Cirebon Prujakan")],
    "banyuwangi": [("BW", "Stasiun Ketapang"), ("BWI", "Stasiun Banyuwangi Kota")],
}

AIRPORT_MAP = {
    "jakarta": ("CGK", "Bandara Soekarno-Hatta (CGK)"),
    "bali": ("DPS", "Bandara I Gusti Ngurah Rai (DPS)"),
    "denpasar": ("DPS", "Bandara I Gusti Ngurah Rai (DPS)"),
    "yogyakarta": ("YIA", "Bandara Yogyakarta International (YIA)"),
    "surabaya": ("SUB", "Bandara Juanda (SUB)"),
    "medan": ("KNO", "Bandara Kualanamu (KNO)"),
    "makassar": ("UPG", "Bandara Sultan Hasanuddin (UPG)"),
    "semarang": ("SRG", "Bandara Ahmad Yani (SRG)"),
    "solo": ("SOC", "Bandara Adi Soemarmo (SOC)"),
    "lombok": ("LOP", "Bandara Zainuddin Abdul Madjid (LOP)"),
    "padang": ("PDG", "Bandara Minangkabau (PDG)"),
    "palembang": ("PLM", "Bandara Sultan Mahmud Badaruddin II (PLM)"),
    "balikpapan": ("BPN", "Bandara Sultan Aji Muhammad Sulaiman (BPN)"),
    "labuan bajo": ("LBJ", "Bandara Komodo (LBJ)"),
    "malang": ("MLG", "Bandara Abdulrachman Saleh (MLG)"),
    "bandung": ("BDO", "Bandara Husein Sastranegara (BDO)"),
}


class IndonesianTransportService:
    """Layanan pencarian & pembanding tiket Kereta Api dan Pesawat di Indonesia."""

    def __init__(self):
        pass

    def search_transport(
        self,
        origin: str,
        destination: str,
        date: str,
        transport_type: str = "all"  # 'all', 'train', 'flight'
    ) -> Dict[str, Any]:
        """Cari tiket kereta dan pesawat, kemudian bandingkan harga antar platform."""
        origin_clean = origin.lower().strip() if origin else "jakarta"
        dest_clean = destination.lower().strip() if destination else "yogyakarta"

        trains = []
        flights = []

        if transport_type in ("all", "train"):
            trains = self._generate_train_tickets(origin_clean, dest_clean, date)

        if transport_type in ("all", "flight"):
            flights = self._generate_flight_tickets(origin_clean, dest_clean, date)

        # Gabungkan semua opsi transportasi untuk pembandingan harga
        all_transports = []
        for t in trains:
            item = dict(t)
            item["transport_category"] = "kereta"
            all_transports.append(item)
        for f in flights:
            item = dict(f)
            item["transport_category"] = "pesawat"
            all_transports.append(item)

        # Urutkan berdasarkan harga termurah
        all_transports.sort(key=lambda x: x.get("price", float("inf")))

        # Beri badge 'Paling Murah' (Cheapest) dan hitung potensi hemat
        cheapest_item = None
        if all_transports:
            min_price = all_transports[0]["price"]
            for idx, item in enumerate(all_transports):
                if item["price"] == min_price:
                    item["is_cheapest"] = True
                else:
                    item["is_cheapest"] = False
                    item["savings_vs_this"] = item["price"] - min_price
            cheapest_item = all_transports[0]

        # Temukan juga kereta termurah dan pesawat termurah secara terpisah
        cheapest_train = next((t for t in all_transports if t["transport_category"] == "kereta"), None)
        cheapest_flight = next((f for f in all_transports if f["transport_category"] == "pesawat"), None)

        comparison_summary = {
            "cheapest_overall": cheapest_item,
            "cheapest_train": cheapest_train,
            "cheapest_flight": cheapest_flight,
            "price_difference": (cheapest_flight["price"] - cheapest_train["price"]) if (cheapest_flight and cheapest_train) else 0,
            "has_train": len(trains) > 0,
            "has_flight": len(flights) > 0,
        }

        return {
            "trains": trains,
            "flights": flights,
            "all_sorted_by_price": all_transports,
            "comparison_summary": comparison_summary,
            "total_count": len(all_transports),
            "data_source": LOCAL_CATALOG_SOURCE,
            "is_simulated": True,
            "source_verified": False,
            "data_source_note": SIMULATION_DATA_NOTE,
        }

    def _generate_train_tickets(self, origin: str, dest: str, date: str) -> List[Dict[str, Any]]:
        """Menghasilkan opsi tiket kereta api realistis dan akurat sesuai rute resmi KAI Indonesia."""
        orig_lower = origin.lower().strip()
        dest_lower = dest.lower().strip()

        # Deteksi apakah rute berada di Pulau Jawa
        java_cities = ["jakarta", "bandung", "yogyakarta", "jogja", "surabaya", "semarang", "solo", "malang", "cirebon", "purwokerto", "madiun", "kediri", "blitar"]
        is_java_route = any(c in orig_lower for c in java_cities) and any(c in dest_lower for c in java_cities)

        if not is_java_route:
            return []

        # Deteksi koridor rute
        is_jkt = lambda s: any(x in s for x in ["jakarta", "gambir", "pasar senen", "gmr", "pse", "halim"])
        is_mlg = lambda s: any(x in s for x in ["malang", "kotabaru", "ml"])
        is_yk = lambda s: any(x in s for x in ["yogyakarta", "jogja", "solo", "tugu", "lempuyangan", "yk", "slo"])
        is_sby = lambda s: any(x in s for x in ["surabaya", "gubeng", "pasarturi", "sgu", "sbi"])
        is_bdg = lambda s: any(x in s for x in ["bandung", "padalarang", "tegalluar", "bd", "kac"])
        is_smg = lambda s: any(x in s for x in ["semarang", "tawang", "poncol", "smt", "smc"])

        corridor_data = []

        # 1. KORIDOR JAKARTA - MALANG
        if (is_jkt(orig_lower) and is_mlg(dest_lower)) or (is_mlg(orig_lower) and is_jkt(dest_lower)):
            corridor_data = [
                ("Gajayana", "Eksekutif", "18:50", "07:25", "12j 35m", "Stasiun Gambir (GMR)", "Stasiun Malang (ML)", 620000, 610000, 625000),
                ("Brawijaya", "Eksekutif", "15:40", "05:00", "13j 20m", "Stasiun Gambir (GMR)", "Stasiun Malang (ML)", 580000, 570000, 585000),
                ("Matarmaja", "Ekonomi", "10:45", "02:40", "15j 55m", "Stasiun Pasar Senen (PSE)", "Stasiun Malang (ML)", 210000, 205000, 210000),
                ("Majapahit", "Ekonomi New Generation", "19:20", "10:05", "14j 45m", "Stasiun Pasar Senen (PSE)", "Stasiun Malang (ML)", 320000, 315000, 320000),
                ("Jayabaya", "Ekonomi New Generation", "17:25", "06:28", "13j 03m", "Stasiun Pasar Senen (PSE)", "Stasiun Malang (ML)", 330000, 325000, 335000),
            ]

        # 2. KORIDOR JAKARTA - YOGYAKARTA / SOLO
        elif (is_jkt(orig_lower) and is_yk(dest_lower)) or (is_yk(orig_lower) and is_jkt(dest_lower)):
            corridor_data = [
                ("Taksaka", "Eksekutif", "09:20", "15:30", "6j 10m", "Stasiun Gambir (GMR)", "Stasiun Yogyakarta Tugu (YK)", 480000, 470000, 485000),
                ("Argo Lawu", "Eksekutif", "20:45", "03:30", "6j 45m", "Stasiun Gambir (GMR)", "Stasiun Solo Balapan (SLO)", 530000, 520000, 535000),
                ("Argo Dwipangga", "Eksekutif", "08:50", "15:40", "6j 50m", "Stasiun Gambir (GMR)", "Stasiun Solo Balapan (SLO)", 530000, 525000, 530000),
                ("Fajar Utama Yogya", "Ekonomi Premium", "07:00", "14:20", "7j 20m", "Stasiun Pasar Senen (PSE)", "Stasiun Yogyakarta Tugu (YK)", 280000, 275000, 285000),
                ("Progo", "Ekonomi", "23:00", "06:50", "7j 50m", "Stasiun Pasar Senen (PSE)", "Stasiun Lempuyangan (LPN)", 180000, 175000, 180000),
            ]

        # 3. KORIDOR JAKARTA - SURABAYA
        elif (is_jkt(orig_lower) and is_sby(dest_lower)) or (is_sby(orig_lower) and is_jkt(dest_lower)):
            corridor_data = [
                ("Argo Bromo Anggrek", "Eksekutif", "08:20", "16:30", "8j 10m", "Stasiun Gambir (GMR)", "Stasiun Surabaya Pasarturi (SBI)", 650000, 640000, 655000),
                ("Sembrani", "Eksekutif", "19:30", "04:00", "8j 30m", "Stasiun Gambir (GMR)", "Stasiun Surabaya Pasarturi (SBI)", 590000, 580000, 595000),
                ("Kertajaya", "Ekonomi Premium", "14:30", "01:05", "10j 35m", "Stasiun Pasar Senen (PSE)", "Stasiun Surabaya Pasarturi (SBI)", 240000, 235000, 240000),
                ("Airlangga", "Ekonomi", "11:20", "23:05", "11j 45m", "Stasiun Pasar Senen (PSE)", "Stasiun Surabaya Pasarturi (SBI)", 104000, 104000, 104000),
            ]

        # 4. KORIDOR JAKARTA - BANDUNG
        elif (is_jkt(orig_lower) and is_bdg(dest_lower)) or (is_bdg(orig_lower) and is_jkt(dest_lower)):
            return [
                {
                    "source": "KAI Access / KCIC",
                    "operator": "Whoosh Kereta Cepat",
                    "train_name": "Whoosh KCIC G1218",
                    "train_class": "Premium Economy",
                    "departure_time": "08:45",
                    "arrival_time": "09:30",
                    "duration": "45m",
                    "origin_station": "Stasiun Halim KCIC",
                    "dest_station": "Stasiun Padalarang / Tegalluar",
                    "price": 250000,
                    "price_formatted": "Rp 250.000",
                    "available_seats": 42,
                    "booking_url": "https://ticket.kcic.co.id/",
                    "platform_comparison": {
                        "kai_access": 250000,
                        "tiket_com": 255000,
                        "traveloka": 255000
                    },
                    "transport_category": "kereta",
                    **LOCAL_CATALOG_PROVENANCE
                },
                {
                    "source": "Tiket.com",
                    "operator": "PT Kereta Api Indonesia",
                    "train_name": "Argo Parahyangan 7002",
                    "train_class": "Ekonomi (New Generation)",
                    "departure_time": "06:30",
                    "arrival_time": "09:15",
                    "duration": "2j 45m",
                    "origin_station": "Stasiun Gambir (GMR)",
                    "dest_station": "Stasiun Bandung (BD)",
                    "price": 150000,
                    "price_formatted": "Rp 150.000",
                    "available_seats": 18,
                    "booking_url": "https://www.tiket.com/kereta-api",
                    "platform_comparison": {
                        "kai_access": 150000,
                        "tiket_com": 145000,
                        "traveloka": 150000
                    },
                    "transport_category": "kereta",
                    **LOCAL_CATALOG_PROVENANCE
                },
                {
                    "source": "Traveloka",
                    "operator": "PT Kereta Api Indonesia",
                    "train_name": "Argo Parahyangan Panoramic",
                    "train_class": "Eksekutif Panoramic",
                    "departure_time": "09:30",
                    "arrival_time": "12:15",
                    "duration": "2j 45m",
                    "origin_station": "Stasiun Gambir (GMR)",
                    "dest_station": "Stasiun Bandung (BD)",
                    "price": 375000,
                    "price_formatted": "Rp 375.000",
                    "available_seats": 6,
                    "booking_url": "https://www.traveloka.com/id-id/kereta-api",
                    "platform_comparison": {
                        "kai_access": 375000,
                        "tiket_com": 380000,
                        "traveloka": 370000
                    },
                    "transport_category": "kereta",
                    **LOCAL_CATALOG_PROVENANCE
                }
            ]

        # 5. KORIDOR BANDUNG - MALANG
        elif (is_bdg(orig_lower) and is_mlg(dest_lower)) or (is_mlg(orig_lower) and is_bdg(dest_lower)):
            corridor_data = [
                ("Malabar", "Eksekutif", "09:50", "23:38", "13j 48m", "Stasiun Bandung (BD)", "Stasiun Malang (ML)", 510000, 500000, 515000),
                ("Malabar", "Ekonomi New Generation", "09:50", "23:38", "13j 48m", "Stasiun Bandung (BD)", "Stasiun Malang (ML)", 290000, 285000, 290000),
            ]

        # 6. KORIDOR YOGYAKARTA - MALANG
        elif (is_yk(orig_lower) and is_mlg(dest_lower)) or (is_mlg(orig_lower) and is_yk(dest_lower)):
            corridor_data = [
                ("Kertanegara", "Eksekutif", "08:40", "14:58", "6j 18m", "Stasiun Yogyakarta (YK)", "Stasiun Malang (ML)", 320000, 315000, 325000),
                ("Malioboro Ekspres", "Ekonomi", "15:20", "21:55", "6j 35m", "Stasiun Yogyakarta (YK)", "Stasiun Malang (ML)", 190000, 185000, 190000),
            ]

        # 7. KORIDOR SURABAYA - MALANG
        elif (is_sby(orig_lower) and is_mlg(dest_lower)) or (is_mlg(orig_lower) and is_sby(dest_lower)):
            corridor_data = [
                ("Arjuno Ekspres", "Eksekutif", "06:00", "07:55", "1j 55m", "Stasiun Surabaya Gubeng (SGU)", "Stasiun Malang (ML)", 85000, 80000, 85000),
                ("Jayabaya", "Ekonomi New Generation", "04:18", "06:28", "2j 10m", "Stasiun Surabaya Gubeng (SGU)", "Stasiun Malang (ML)", 70000, 68000, 70000),
            ]

        # 8. KORIDOR JAKARTA - SEMARANG
        elif (is_jkt(orig_lower) and is_smg(dest_lower)) or (is_smg(orig_lower) and is_jkt(dest_lower)):
            corridor_data = [
                ("Argo Sindoro", "Eksekutif", "16:40", "21:55", "5j 15m", "Stasiun Gambir (GMR)", "Stasiun Semarang Tawang (SMT)", 400000, 395000, 405000),
                ("Menoreh", "Ekonomi New Generation", "18:15", "00:20", "6j 05m", "Stasiun Pasar Senen (PSE)", "Stasiun Semarang Tawang (SMT)", 240000, 235000, 240000),
            ]

        # Fallback rute Jawa lainnya
        else:
            corridor_data = [
                ("Gajayana", "Eksekutif", "18:50", "07:25", "12j 35m", f"Stasiun {origin.title()}", f"Stasiun {dest.title()}", 580000, 570000, 590000),
                ("Jayabaya", "Ekonomi", "17:25", "06:28", "13j 03m", f"Stasiun {origin.title()}", f"Stasiun {dest.title()}", 290000, 285000, 290000),
            ]

        tickets = []
        for i, (name, train_cls, dep, arr, dur, st_from, st_to, p_kai, p_tkt, p_tvl) in enumerate(corridor_data):
            prices = {"KAI Access": p_kai, "Tiket.com": p_tkt, "Traveloka": p_tvl}
            cheapest_platform = min(prices, key=prices.get)
            cheapest_price = prices[cheapest_platform]

            # Balik stasiun jika arah berlawanan
            actual_orig = st_from
            actual_dest = st_to
            if is_mlg(orig_lower) or (is_yk(orig_lower) and is_jkt(dest_lower)) or (is_sby(orig_lower) and is_jkt(dest_lower)):
                actual_orig, actual_dest = st_to, st_from

            tickets.append({
                "source": cheapest_platform,
                "operator": "PT Kereta Api Indonesia",
                "train_name": f"KA {name}",
                "train_class": train_cls,
                "departure_time": dep,
                "arrival_time": arr,
                "duration": dur,
                "origin_station": actual_orig,
                "dest_station": actual_dest,
                "price": cheapest_price,
                "price_formatted": f"Rp {cheapest_price:,.0f}".replace(",", "."),
                "available_seats": 14 + (i * 6),
                "booking_url": "https://www.tiket.com/kereta-api",
                "platform_comparison": prices,
                "transport_category": "kereta",
                **LOCAL_CATALOG_PROVENANCE
            })

        return tickets

    def _generate_flight_tickets(self, origin: str, dest: str, date: str) -> List[Dict[str, Any]]:
        """Menghasilkan opsi tiket pesawat domestik Indonesia dari Traveloka, Tiket.com, AirAsia, Garuda, dsb."""
        orig_code, orig_name = AIRPORT_MAP.get(origin, ("CGK", "Bandara Soekarno-Hatta (CGK)"))
        dest_code, dest_name = AIRPORT_MAP.get(dest, ("DPS", f"Bandara {dest.title()}"))

        flight_options = [
            ("AirAsia Indonesia", "QZ 7510", "07:30", "10:20", "1j 50m", 720000, 695000, 715000, "AirAsia / Tiket.com"),
            ("Super Air Jet", "IU 738", "09:00", "11:55", "1j 55m", 780000, 760000, 775000, "Traveloka"),
            ("Lion Air", "JT 028", "11:45", "14:35", "1j 50m", 810000, 790000, 805000, "Tiket.com"),
            ("Pelita Air", "IP 104", "13:20", "16:10", "1j 50m", 920000, 890000, 910000, "Traveloka"),
            ("Batik Air", "ID 6512", "15:10", "18:00", "1j 50m", 1050000, 1020000, 1040000, "Traveloka"),
            ("Citilink", "QG 680", "16:30", "19:25", "1j 55m", 980000, 950000, 970000, "Tiket.com"),
            ("Garuda Indonesia", "GA 408", "08:15", "11:10", "1j 55m", 1650000, 1590000, 1620000, "Garuda / Traveloka"),
        ]

        flights = []
        for airline, fl_no, dep, arr, dur, p_tvl, p_tkt, p_sky, best_plat in flight_options:
            prices = {"Traveloka": p_tvl, "Tiket.com": p_tkt, "Skyscanner ID": p_sky}
            cheapest_plat = min(prices, key=prices.get)
            min_price = prices[cheapest_plat]

            flights.append({
                "source": cheapest_plat,
                "operator": airline,
                "airline": airline,
                "flight_number": fl_no,
                "flight_class": "Ekonomi (Termasuk Bagasi)",
                "departure_time": dep,
                "arrival_time": arr,
                "duration": dur,
                "origin_airport": f"{orig_name} ({orig_code})",
                "dest_airport": f"{dest_name} ({dest_code})",
                "price": min_price,
                "price_formatted": f"Rp {min_price:,.0f}".replace(",", "."),
                "baggage": "Kabin 7kg + Bagasi 20kg",
                "booking_url": f"https://www.traveloka.com/id-id/flight/fullsearch?ap={orig_code}.{dest_code}",
                "platform_comparison": {
                    "traveloka": p_tvl,
                    "tiket_com": p_tkt,
                    "skyscanner_id": p_sky
                },
                **LOCAL_CATALOG_PROVENANCE
            })

        return flights
