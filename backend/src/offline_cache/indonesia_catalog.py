"""Katalog komprehensif destinasi, tempat wisata, kuliner, dan penginapan di Indonesia."""

from typing import Dict, List, Any

INDONESIA_DESTINATIONS: Dict[str, Dict[str, Any]] = {
    "bali": {
        "name": "Bali (Denpasar)",
        "airport": "DPS",
        "stations": [],
        "attractions": [
            {
                "name": "Pura Tanah Lot",
                "description": "Pura laut ikonik di atas batu karang dengan pemandangan matahari terbenam spektakuler.",
                "entrance_fee": "Rp 30.000 - Rp 60.000",
                "operating_hours": "07:00 - 19:00 WITA",
                "category": "Wisata Budaya & Alam",
                "rating": 4.8,
                "location": "Tabanan, Bali"
            },
            {
                "name": "Pura Luhur Uluwatu",
                "description": "Pura di tebing setinggi 70 meter menghadap Samudera Hindia dengan pertunjukan Tari Kecak magis.",
                "entrance_fee": "Rp 50.000",
                "operating_hours": "07:00 - 19:00 WITA",
                "category": "Wisata Budaya & Tari",
                "rating": 4.9,
                "location": "Kuta Selatan, Badung"
            },
            {
                "name": "Tegalalang Rice Terrace",
                "description": "Hamparan sawah terasering hijau bertingkat dengan ayunan ekstrem dan kafe pemandangan alam.",
                "entrance_fee": "Rp 25.000",
                "operating_hours": "08:00 - 18:00 WITA",
                "category": "Wisata Alam",
                "rating": 4.7,
                "location": "Ubud, Gianyar"
            },
            {
                "name": "Pantai Pandawa",
                "description": "Pantai pasir putih dengan tebing kapur berukir patung panca pandawa dan air laut tenang.",
                "entrance_fee": "Rp 15.000",
                "operating_hours": "07:00 - 18:30 WITA",
                "category": "Pantai & Bahari",
                "rating": 4.6,
                "location": "Kutuh, Badung"
            },
            {
                "name": "Garuda Wisnu Kencana (GWK)",
                "description": "Taman budaya megah dengan patung Dewa Wisnu menunggangi Garuda setinggi 121 meter.",
                "entrance_fee": "Rp 125.000",
                "operating_hours": "09:00 - 20:00 WITA",
                "category": "Landmark Budaya",
                "rating": 4.7,
                "location": "Ungasan, Badung"
            }
        ],
        "culinary": [
            {
                "name": "Ayam Betutu Khas Gilimanuk",
                "specialty": "Ayam Betutu kuah pedas bumbu rempah base genep khas Bali",
                "price_range": "Rp 45.000 - Rp 110.000",
                "location": "Kuta & Denpasar",
                "rating": 4.7,
                "notes": "Legendaris, pilihan kuah atau goreng dengan sambal matah dan plecing kangkung"
            },
            {
                "name": "Warung Nasi Pedas Ibu Andika",
                "specialty": "Nasi campur dengan aneka lauk pedas gurih seperti usus krispi, kulit, dan paru",
                "price_range": "Rp 25.000 - Rp 50.000",
                "location": "Jl. Raya Kuta",
                "rating": 4.5,
                "notes": "Buka 24 jam, favorit wisatawan lokal & internasional"
            },
            {
                "name": "Bebek Tepi Sawah Restaurant Ubud",
                "specialty": "Crispy Duck bebek goreng garing dengan pemandangan hamparan sawah Ubud",
                "price_range": "Rp 95.000 - Rp 160.000",
                "location": "Jl. Raya Goa Gajah, Ubud",
                "rating": 4.6,
                "notes": "Suasana asri dengan 3 macam sambal khas Bali"
            },
            {
                "name": "Sate Lilit & Ikan Bakar Jimbaran",
                "specialty": "Seafood segar bakar bumbu khas Jimbaran di tepi pantai saat senja",
                "price_range": "Rp 70.000 - Rp 180.000",
                "location": "Pantai Muaya Jimbaran",
                "rating": 4.8,
                "notes": "Pengalaman makan malam romantis tepat di atas pasir pantai"
            }
        ],
        "hotels": [
            {
                "name": "The Anvaya Beach Resort Bali",
                "category": "Resort Bintang 5",
                "rating": 4.8,
                "prices": {"traveloka": 1650000, "tiket_com": 1580000, "agoda": 1620000, "booking_com": 1700000},
                "location": "Kuta, Bali",
                "amenities": ["Akses Pantai Pribadi", "Kolam Renang Infinity", "Sarapan Mewah", "Spa & Gym"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/the-anvaya-beach-resort-bali"
            },
            {
                "name": "Amnaya Resort Kuta",
                "category": "Boutique Resort Bintang 4",
                "rating": 4.9,
                "prices": {"traveloka": 890000, "tiket_com": 850000, "agoda": 910000, "booking_com": 930000},
                "location": "Kartika Plaza, Kuta",
                "amenities": ["Suasana Tenang", "Restoran Sukun", "Kolam Renang", "Dekat Mall"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/amnaya-resort-kuta"
            },
            {
                "name": "Kuta Paradiso Hotel",
                "category": "Hotel Bintang 5",
                "rating": 4.5,
                "prices": {"traveloka": 780000, "tiket_com": 795000, "agoda": 750000, "booking_com": 820000},
                "location": "Kuta, Bali",
                "amenities": ["Lagoon Pool", "Family Friendly", "Dekat Pantai Kuta", "Free Wi-Fi"],
                "booking_url": "https://www.agoda.com/kuta-paradiso-hotel"
            },
            {
                "name": "Grand Mas Hotel Sunset Road",
                "category": "Budget Modern Hotel Bintang 3",
                "rating": 4.4,
                "prices": {"traveloka": 310000, "tiket_com": 290000, "agoda": 320000, "booking_com": 340000},
                "location": "Sunset Road, Kuta",
                "amenities": ["Kolam Renang", "AC Dingin", "Restoran", "Akses Mudah"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/grandmas-plus-hotel-sunset-road"
            }
        ]
    },
    "yogyakarta": {
        "name": "Yogyakarta",
        "airport": "YIA",
        "stations": ["YK (Tugu)", "LPN (Lempuyangan)"],
        "attractions": [
            {
                "name": "Candi Prambanan",
                "description": "Candi Hindu terbesar dan termegah di Indonesia dengan relief kisah Ramayana yang memukau.",
                "entrance_fee": "Rp 50.000",
                "operating_hours": "06:30 - 17:00 WIB",
                "category": "Cagar Budaya UNESCO",
                "rating": 4.9,
                "location": "Sleman, D.I. Yogyakarta"
            },
            {
                "name": "Keraton Ngayogyakarta Hadiningrat",
                "description": "Istana resmi Kesultanan Yogyakarta yang sarat sejarah, museum pusaka, dan pertunjukan gamelan.",
                "entrance_fee": "Rp 15.000",
                "operating_hours": "08:30 - 14:00 WIB",
                "category": "Istana & Budaya",
                "rating": 4.7,
                "location": "Kraton, Kota Yogyakarta"
            },
            {
                "name": "Tamansari Water Castle",
                "description": "Situs bekas pemandian putri raja dengan lorong bawah tanah dan masjid bawah tanah unik.",
                "entrance_fee": "Rp 15.000",
                "operating_hours": "09:00 - 15:00 WIB",
                "category": "Situs Bersejarah",
                "rating": 4.6,
                "location": "Patehan, Kraton"
            },
            {
                "name": "Jalan Malioboro & Titik Nol KM",
                "description": "Pusat perbelanjaan oleh-oleh, musisi jalanan, delman, dan suasana malam khas Yogyakarta.",
                "entrance_fee": "Gratis",
                "operating_hours": "24 Jam",
                "category": "Pusat Kota & Belanja",
                "rating": 4.8,
                "location": "Malioboro, Yogyakarta"
            },
            {
                "name": "HeHa Sky View",
                "description": "Destinasi hits di ketinggian bukit Patuk dengan pemandangan gemerlap lampu kota Yogya.",
                "entrance_fee": "Rp 25.000 - Rp 35.000",
                "operating_hours": "10:00 - 21:00 WIB",
                "category": "Pemandangan & Foto Hits",
                "rating": 4.5,
                "location": "Patuk, Gunungkidul"
            }
        ],
        "culinary": [
            {
                "name": "Gudeg Yu Djum Wijilan 167",
                "specialty": "Gudeg kering khas Yogya komplit dengan krecek pedas, ayam kampung, dan telur areh",
                "price_range": "Rp 20.000 - Rp 45.000",
                "location": "Jl. Wijilan No. 167",
                "rating": 4.8,
                "notes": "Pelopor gudeg kering legendaris sejak tahun 1950-an, cocok untuk makan di tempat maupun besek oleh-oleh"
            },
            {
                "name": "Sate Klathak Pak Pong",
                "specialty": "Sate kambing muda ditusuk jeruji besi sepeda dengan bumbu garam gurih dan kuah gulai pedas",
                "price_range": "Rp 30.000 - Rp 60.000",
                "location": "Jl. Sultan Agung, Bantul",
                "rating": 4.7,
                "notes": "Daging sangat empuk, wajib dicoba bersama kicik dan tongseng kambing"
            },
            {
                "name": "Angkringan Kopi Jos Lik Man",
                "specialty": "Kopi panas diseduh arang menyala (Kopi Jos) ditemani nasi kucing dan aneka sate puyuh/usus",
                "price_range": "Rp 5.000 - Rp 20.000",
                "location": "Dekat Stasiun Tugu",
                "rating": 4.6,
                "notes": "Cita rasa otentik nongkrong malam khas Kota Pelajar"
            },
            {
                "name": "Mangut Lele Mbah Marto",
                "specialty": "Lele asap dimasak kuah santan cabai rawit super pedas dan gurih",
                "price_range": "Rp 25.000 - Rp 40.000",
                "location": "Sewon, Bantul",
                "rating": 4.7,
                "notes": "Makan langsung di dapur tradisional pawon kayu bakar"
            }
        ],
        "hotels": [
            {
                "name": "The Phoenix Hotel Yogyakarta - MGallery",
                "category": "Hotel Bintang 5 Bersejarah",
                "rating": 4.8,
                "prices": {"traveloka": 1150000, "tiket_com": 1090000, "agoda": 1120000, "booking_com": 1180000},
                "location": "Jl. Jenderal Sudirman, Jetis",
                "amenities": ["Arsitektur Kolonial Mewah", "Kolam Renang", "Dekat Tugu Yogya", "Restoran"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/the-phoenix-hotel-yogyakarta"
            },
            {
                "name": "Harper Malioboro Yogyakarta",
                "category": "Hotel Bintang 4",
                "rating": 4.7,
                "prices": {"traveloka": 760000, "tiket_com": 720000, "agoda": 745000, "booking_com": 780000},
                "location": "Jl. Mangkubumi, Dekat Malioboro",
                "amenities": ["Jalan Kaki ke Malioboro & Stasiun Tugu", "Kolam Renang", "Sarapan Lengkap"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/harper-malioboro"
            },
            {
                "name": "Ibis Styles Yogyakarta",
                "category": "Hotel Bintang 3 Modern",
                "rating": 4.5,
                "prices": {"traveloka": 540000, "tiket_com": 510000, "agoda": 525000, "booking_com": 550000},
                "location": "Jl. Dagen, Malioboro",
                "amenities": ["Rooftop Pool & Bar", "Akses Langsung Malioboro", "Desain Ceria"],
                "booking_url": "https://www.agoda.com/ibis-styles-yogyakarta-hotel"
            },
            {
                "name": "Dparagon Seturan Guesthouse",
                "category": "Budget Homestay Nyaman",
                "rating": 4.3,
                "prices": {"traveloka": 180000, "tiket_com": 165000, "agoda": 175000, "booking_com": 190000},
                "location": "Seturan, Depok, Sleman",
                "amenities": ["AC", "Smart TV", "Kamar Mandi Dalam", "Free Wi-Fi"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/dparagon-seturan"
            }
        ]
    },
    "bandung": {
        "name": "Bandung",
        "airport": "BDO / HLP (Whoosh)",
        "stations": ["BD (Bandung)", "KAC (Kiaracondong)", "TCC (Tegalluar KCIC)", "PDL (Padalarang KCIC)"],
        "attractions": [
            {
                "name": "Kawah Putih Ciwidey",
                "description": "Danau kawah vulkanik berwarna putih kehijauan memesona dengan udara sejuk pegunungan.",
                "entrance_fee": "Rp 28.000",
                "operating_hours": "07:30 - 17:00 WIB",
                "category": "Wisata Kawah & Alam",
                "rating": 4.8,
                "location": "Ciwidey, Kab. Bandung"
            },
            {
                "name": "Orchid Forest Cikole",
                "description": "Hutan pinus asri dengan koleksi anggrek terbesar di Indonesia dan jembatan gantung bercahaya.",
                "entrance_fee": "Rp 40.000",
                "operating_hours": "09:00 - 18:00 WIB",
                "category": "Alam & Spot Foto",
                "rating": 4.7,
                "location": "Lembang, Bandung Barat"
            },
            {
                "name": "Tangkuban Perahu",
                "description": "Gunung api legendaris dengan Kawah Ratu raksasa yang bisa diakses langsung dengan mobil.",
                "entrance_fee": "Rp 35.000",
                "operating_hours": "08:00 - 17:00 WIB",
                "category": "Geowisata Vulkanik",
                "rating": 4.6,
                "location": "Subang - Lembang"
            },
            {
                "name": "Jalan Braga & Asia Afrika",
                "description": "Kawasan heritage dengan bangunan art-deco kolonial, kafe hits, dan lukisan jalanan.",
                "entrance_fee": "Gratis",
                "operating_hours": "24 Jam",
                "category": "Pusat Kota & Sejarah",
                "rating": 4.7,
                "location": "Pusat Kota Bandung"
            }
        ],
        "culinary": [
            {
                "name": "Batagor Kingsley",
                "specialty": "Batagor dan siomay ikan tenggiri asli ukuran besar dengan bumbu kacang gurih renyah",
                "price_range": "Rp 30.000 - Rp 60.000",
                "location": "Jl. Veteran No. 25, Bandung",
                "rating": 4.8,
                "notes": "Batagor paling terkenal di Bandung, sangat cocok untuk oleh-oleh beku maupun makan di tempat"
            },
            {
                "name": "Paskal Food Market 23",
                "specialty": "Pusat kuliner outdoor dengan lebih dari 100 booth makanan khas Sunda, Nusantara, dan Oriental",
                "price_range": "Rp 25.000 - Rp 75.000",
                "location": "Paskal Hyper Square, Jl. Pasir Kaliki",
                "rating": 4.7,
                "notes": "Suasana ramai malam hari dengan kolam air mancur dan live music"
            },
            {
                "name": "Mie Naripan",
                "specialty": "Mie yamin manis & asin legendaris dengan kuah baso babat spesial",
                "price_range": "Rp 35.000 - Rp 55.000",
                "location": "Jl. Naripan No. 108",
                "rating": 4.6,
                "notes": "Berdiri sejak 1965, tekstur mie kenyal dengan cita rasa otentik"
            },
            {
                "name": "Warung Nasi Ibu Imas",
                "specialty": "Ayam bakar karedok leunca, tahu tempe goreng, dan sambal dadak super pedas",
                "price_range": "Rp 20.000 - Rp 45.000",
                "location": "Jl. Balonggede, Regol",
                "rating": 4.7,
                "notes": "Spesialis masakan Sunda pedas nikmat yang selalu ramai antrean"
            }
        ],
        "hotels": [
            {
                "name": "Padma Hotel Bandung",
                "category": "Resort Bintang 5 Lembah Hijau",
                "rating": 4.9,
                "prices": {"traveloka": 1850000, "tiket_com": 1790000, "agoda": 1820000, "booking_com": 1900000},
                "location": "Ciumbuleuit, Bandung",
                "amenities": ["Pemandangan Lembah Hijau", "Kolam Air Hangat", "Afternoon Tea Gratis", "Outbound"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/padma-hotel-bandung"
            },
            {
                "name": "De Braga by ARTOTEL",
                "category": "Art Hotel Bintang 4",
                "rating": 4.7,
                "prices": {"traveloka": 680000, "tiket_com": 640000, "agoda": 660000, "booking_com": 700000},
                "location": "Jl. Braga No. 10, Bandung",
                "amenities": ["Lokasi Terbaik di Jalan Braga", "Bistro & Cafe", "Kolam Renang", "Kamar Estetik"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/de-braga-by-artotel"
            },
            {
                "name": "Yello Hotel Paskal Bandung",
                "category": "Urban Hotel Bintang 3",
                "rating": 4.6,
                "prices": {"traveloka": 480000, "tiket_com": 450000, "agoda": 470000, "booking_com": 495000},
                "location": "Pasir Kaliki, Dekat Stasiun Bandung",
                "amenities": ["Terhubung dengan Mall 23 Paskal", "Dekat Food Market", "Desain Ceria"],
                "booking_url": "https://www.agoda.com/yello-hotel-paskal-bandung"
            },
            {
                "name": "Bobobox Pods Dago",
                "category": "Smart Capsule Pod Modern",
                "rating": 4.5,
                "prices": {"traveloka": 210000, "tiket_com": 195000, "agoda": 205000, "booking_com": 220000},
                "location": "Jl. Ir. H. Juanda (Dago), Bandung",
                "amenities": ["Kontrol Lampu IoT via App", "AC Sejuk", "Quiet Pods", "Dekat Cafe Dago"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/bobobox-pods-dago"
            }
        ]
    },
    "surabaya": {
        "name": "Surabaya",
        "airport": "SUB",
        "stations": ["SGU (Gubeng)", "SBI (Pasar Turi)", "WO (Wonokromo)"],
        "attractions": [
            {
                "name": "Monumen Kapal Selam (Monkasel)",
                "description": "Kapal selam asli KRI Pasopati 410 buatan Soviet yang disulap menjadi museum edukasi maritim.",
                "entrance_fee": "Rp 15.000",
                "operating_hours": "08:00 - 20:00 WIB",
                "category": "Museum Sejarah Maritim",
                "rating": 4.6,
                "location": "Genteng, Surabaya"
            },
            {
                "name": "Jembatan Suramadu",
                "description": "Jembatan kabel terpanjang di Indonesia yang menghubungkan Pulau Jawa dan Madura di atas Selat Madura.",
                "entrance_fee": "Gratis",
                "operating_hours": "24 Jam",
                "category": "Landmark Arsitektur",
                "rating": 4.7,
                "location": "Kenjeran, Surabaya"
            },
            {
                "name": "Kebun Binatang Surabaya (KBS)",
                "description": "Salah satu kebun binatang tertua dan terlengkap di Asia Tenggara dengan koleksi satwa langka.",
                "entrance_fee": "Rp 15.000",
                "operating_hours": "08:00 - 16:00 WIB",
                "category": "Wisata Satwa & Edukasi",
                "rating": 4.4,
                "location": "Wonokromo, Surabaya"
            },
            {
                "name": "House of Sampoerna",
                "description": "Museum cagar budaya kolonial Belanda dengan arsitektur klasik dan sejarah tembakau nusantara.",
                "entrance_fee": "Gratis",
                "operating_hours": "09:00 - 18:00 WIB",
                "category": "Heritage & Sejarah",
                "rating": 4.8,
                "location": "Krembangan, Surabaya"
            }
        ],
        "culinary": [
            {
                "name": "Rawon Setan Mbak Endang",
                "specialty": "Rawon daging sapi empuk dengan kuah keluak pekat hitam gurih ditemani sambal terasi dan telur asin",
                "price_range": "Rp 35.000 - Rp 55.000",
                "location": "Jl. Embong Malang No. 78",
                "rating": 4.7,
                "notes": "Pelopor rawon malam legendaris Surabaya, kuahnya kaya rempah dan medok"
            },
            {
                "name": "Bebek Sinjay Bangkalan",
                "specialty": "Bebek goreng kremes gurih disajikan dengan sambal pencit (mangga muda) pedas asam segar",
                "price_range": "Rp 28.000 - Rp 45.000",
                "location": "Kaza City Mall / Akses Suramadu",
                "rating": 4.8,
                "notes": "Cita rasa khas bebek Madura yang sangat krispi dan sambal mangga unik"
            },
            {
                "name": "Lontong Balap Garuda Pak Gendut",
                "specialty": "Lontong, tauge segar, tahu goreng, lentho kacang tolo, dan kuah petis gurih",
                "price_range": "Rp 18.000 - Rp 30.000",
                "location": "Jl. Prof. Dr. Moestopo",
                "rating": 4.6,
                "notes": "Wajib ditambah sate kerang bumbu petis manis pedas"
            }
        ],
        "hotels": [
            {
                "name": "Hotel Majapahit Surabaya - MGallery",
                "category": "Heritage Hotel Bintang 5",
                "rating": 4.8,
                "prices": {"traveloka": 1350000, "tiket_com": 1280000, "agoda": 1310000, "booking_com": 1390000},
                "location": "Jl. Tunjungan No. 65, Surabaya",
                "amenities": ["Situs Bersejarah Insiden Bendera", "Taman Kolonial Asri", "Kolam Renang Mewah"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/hotel-majapahit-surabaya"
            },
            {
                "name": "Four Points by Sheraton Surabaya",
                "category": "Hotel Bintang 4",
                "rating": 4.7,
                "prices": {"traveloka": 880000, "tiket_com": 840000, "agoda": 860000, "booking_com": 900000},
                "location": "Tunjungan Plaza, Jl. Embong Malang",
                "amenities": ["Akses Langsung ke Tunjungan Plaza Mall", "Infinity Pool", "Restoran"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/four-points-by-sheraton-surabaya"
            },
            {
                "name": "POP! Hotel Stasiun Kota Surabaya",
                "category": "Budget Hotel Bintang 2",
                "rating": 4.3,
                "prices": {"traveloka": 270000, "tiket_com": 250000, "agoda": 260000, "booking_com": 285000},
                "location": "Jl. Waspada, Dekat Stasiun Pasar Turi",
                "amenities": ["Dekat Stasiun", "AC", "Wi-Fi Cepat", "Kamar Bersih"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/pop-hotel-stasiun-kota-surabaya"
            }
        ]
    },
    "jakarta": {
        "name": "Jakarta",
        "airport": "CGK / HLP",
        "stations": ["GMR (Gambir)", "PSE (Pasar Senen)", "HLP (Halim KCIC)"],
        "attractions": [
            {
                "name": "Monumen Nasional (Monas)",
                "description": "Tugu kebanggaan bangsa setinggi 132 meter dengan cawan emas dan museum sejarah perjuangan.",
                "entrance_fee": "Rp 15.000 - Rp 25.000",
                "operating_hours": "08:00 - 16:00 WIB",
                "category": "Landmark Nasional",
                "rating": 4.7,
                "location": "Gambir, Jakarta Pusat"
            },
            {
                "name": "Kawasan Kota Tua & Museum Fatahillah",
                "description": "Kawasan peninggalan Batavia lama dengan sepeda ontel warna-warni, museum, dan kafe klasik.",
                "entrance_fee": "Rp 5.000 - Rp 10.000",
                "operating_hours": "08:00 - 18:00 WIB",
                "category": "Wisata Sejarah",
                "rating": 4.6,
                "location": "Pinangsia, Tamansari"
            },
            {
                "name": "Taman Mini Indonesia Indah (TMII)",
                "description": "Taman budaya miniatur kepulauan nusantara yang telah direvitalisasi dengan anjungan daerah modern.",
                "entrance_fee": "Rp 25.000",
                "operating_hours": "06:00 - 20:00 WIB",
                "category": "Budaya & Edukasi",
                "rating": 4.8,
                "location": "Cipayung, Jakarta Timur"
            }
        ],
        "culinary": [
            {
                "name": "Soto Betawi H. Husein",
                "specialty": "Soto daging dan jeroan sapi empuk dengan kuah santan susu gurih kaya bumbu minyak samin",
                "price_range": "Rp 35.000 - Rp 50.000",
                "location": "Jl. Padang Panjang No. 6C, Manggarai",
                "rating": 4.8,
                "notes": "Soto Betawi paling otentik di Jakarta, kuahnya gurih mantap tanpa bau perengus"
            },
            {
                "name": "Gado-Gado Bon-Bin Cikini",
                "specialty": "Gado-gado siram bumbu kacang sangrai halus legendaris sejak tahun 1960",
                "price_range": "Rp 35.000 - Rp 50.000",
                "location": "Jl. Cikini IV No. 5",
                "rating": 4.7,
                "notes": "Rasa saus kacang legit resep turun temurun dengan lontong pulen"
            }
        ],
        "hotels": [
            {
                "name": "Hotel Indonesia Kempinski Jakarta",
                "category": "Luxury Hotel Bintang 5",
                "rating": 4.9,
                "prices": {"traveloka": 2400000, "tiket_com": 2350000, "agoda": 2380000, "booking_com": 2450000},
                "location": "Bundaran HI, MH Thamrin",
                "amenities": ["Pemandangan Bundaran HI", "Akses Langsung Grand Indonesia", "Kolam Renang Rooftop"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/hotel-indonesia-kempinski-jakarta"
            },
            {
                "name": "Artotel Thamrin Jakarta",
                "category": "Desain Hotel Bintang 4",
                "rating": 4.6,
                "prices": {"traveloka": 750000, "tiket_com": 710000, "agoda": 730000, "booking_com": 770000},
                "location": "Jl. Sunda, Thamrin",
                "amenities": ["Desain Mural Seniman Lokal", "Rooftop Bar", "Dekat Stasiun MRT"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/artotel-thamrin-jakarta"
            }
        ]
    },
    "malang": {
        "name": "Malang / Batu",
        "airport": "MLG / SUB",
        "stations": ["ML (Malang Kota Baru)", "MLK (Malang Kota Lama)"],
        "attractions": [
            {
                "name": "Jatim Park 2 (Batu Secret Zoo)",
                "description": "Kebun binatang modern bertaraf internasional dengan Museum Satwa dan wahana edukasi.",
                "entrance_fee": "Rp 110.000 - Rp 140.000",
                "operating_hours": "08:30 - 16:30 WIB",
                "category": "Wisata Keluarga & Satwa",
                "rating": 4.9,
                "location": "Batu, Jawa Timur"
            },
            {
                "name": "Gunung Bromo Sunrise Tour",
                "description": "Pesona matahari terbit di lautan pasir Bromo, kawah aktif, dan bukit teletubbies.",
                "entrance_fee": "Rp 34.000 - Rp 250.000",
                "operating_hours": "00:00 - 12:00 WIB (Midnight Tour)",
                "category": "Wisata Gunung Api & Sunrise",
                "rating": 5.0,
                "location": "Taman Nasional Bromo Tengger Semeru"
            },
            {
                "name": "Kampung Warna-Warni Jodipan",
                "description": "Pemukiman tepi sungai dengan rumah warna-warni cerah dan jembatan kaca gantung.",
                "entrance_fee": "Rp 5.000",
                "operating_hours": "07:00 - 18:00 WIB",
                "category": "Spot Foto Instagramable",
                "rating": 4.5,
                "location": "Blimbing, Kota Malang"
            }
        ],
        "culinary": [
            {
                "name": "Bakso Bakar Pak Man",
                "specialty": "Bakso sapi bakar bumbu kecap pedas gurih dengan aroma arang menggoda",
                "price_range": "Rp 25.000 - Rp 45.000",
                "location": "Jl. Diponegoro No. 19, Klojen",
                "rating": 4.7,
                "notes": "Pelopor bakso bakar khas Malang yang selalu ramai dikunjungi"
            },
            {
                "name": "Toko Oen Malang",
                "specialty": "Es krim homemade kuno gaya kolonial Belanda, steak lidah, dan kue kering jadul",
                "price_range": "Rp 30.000 - Rp 70.000",
                "location": "Jl. Jenderal Basuki Rahmat No. 5",
                "rating": 4.6,
                "notes": "Berdiri sejak 1930, atmosfer tempo doeloe yang sangat kental"
            }
        ],
        "hotels": [
            {
                "name": "The Singhasari Resort Batu",
                "category": "Resort Bintang 5",
                "rating": 4.8,
                "prices": {"traveloka": 1150000, "tiket_com": 1090000, "agoda": 1120000, "booking_com": 1180000},
                "location": "Batu, Malang",
                "amenities": ["Kolam Renang Anak", "Pemandangan Gunung Panderman", "Restoran"],
                "booking_url": "https://www.tiket.com/hotel/indonesia/the-singhasari-resort"
            },
            {
                "name": "Hotel Tugu Malang",
                "category": "Museum Boutique Hotel Bintang 5",
                "rating": 4.8,
                "prices": {"traveloka": 1250000, "tiket_com": 1200000, "agoda": 1230000, "booking_com": 1270000},
                "location": "Klojen, Depan Alun-Alun Tugu Malang",
                "amenities": ["Koleksi Barang Antik Indonesia", "Spa Mewah", "Suasana Magis"],
                "booking_url": "https://www.traveloka.com/id-id/hotel/indonesia/hotel-tugu-malang"
            }
        ]
    }
}


def get_city_data(query: str) -> Dict[str, Any]:
    """Helper untuk mengambil data destinasi berdasarkan kecocokan nama kota."""
    query_clean = query.lower().strip()
    for key, data in INDONESIA_DESTINATIONS.items():
        if key in query_clean or query_clean in key or query_clean in data["name"].lower():
            return data
    
    # Fallback default untuk kota Indonesia lainnya
    title = query.title()
    return {
        "name": title,
        "airport": "ID",
        "stations": [f"{title[:3].upper()} (Stasiun {title})"],
        "attractions": [
            {
                "name": f"Alun-Alun & Landmark Kota {title}",
                "description": f"Pusat kota {title} dengan ruang terbuka hijau, monumen ikonik, dan area berkumpul warga.",
                "entrance_fee": "Gratis",
                "operating_hours": "24 Jam",
                "category": "Pusat Kota & Budaya",
                "rating": 4.5,
                "location": f"Pusat Kota {title}"
            },
            {
                "name": f"Wisata Alam & Panorama {title}",
                "description": f"Pemandangan alam asri dan spot foto favorit di sekitar {title}.",
                "entrance_fee": "Rp 15.000 - Rp 30.000",
                "operating_hours": "08:00 - 17:00 WIB",
                "category": "Wisata Alam",
                "rating": 4.6,
                "location": f"Kabupaten {title}"
            }
        ],
        "culinary": [
            {
                "name": f"Pusat Kuliner Khas {title}",
                "specialty": f"Makanan dan jajanan tradisional otentik khas daerah {title}",
                "price_range": "Rp 20.000 - Rp 45.000",
                "location": f"Pusat Kuliner {title}",
                "rating": 4.6,
                "notes": f"Pilihan makanan khas legendaris di {title}"
            }
        ],
        "hotels": [
            {
                "name": f"Grand Hotel {title}",
                "category": "Hotel Bintang 4 Modern",
                "rating": 4.6,
                "prices": {"traveloka": 550000, "tiket_com": 520000, "agoda": 540000, "booking_com": 570000},
                "location": f"Pusat Kota {title}",
                "amenities": ["Kolam Renang", "Restoran", "Sarapan", "Free Wi-Fi"],
                "booking_url": f"https://www.tiket.com/hotel/indonesia/{title.lower()}"
            },
            {
                "name": f"Santika Hotel {title}",
                "category": "Hotel Bintang 3 Nyaman",
                "rating": 4.5,
                "prices": {"traveloka": 420000, "tiket_com": 395000, "agoda": 410000, "booking_com": 435000},
                "location": f"Area Strategis {title}",
                "amenities": ["Kamar Nyaman", "Restoran Tradisional", "Wi-Fi Cepat"],
                "booking_url": f"https://www.traveloka.com/id-id/hotel/indonesia/{title.lower()}"
            }
        ]
    }
