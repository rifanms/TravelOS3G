'use client';

import { useState } from 'react';
import { CameraOff } from 'lucide-react';
import { photoKey } from '../lib/result-photos';

const photos = {
  tanahLot: { image: '8/80/TanahLot.jpg/330px-TanahLot.jpg', file: 'TanahLot.jpg', subject: 'Tanah Lot, Bali', author: 'Kandoi.sid', license: 'by-sa/3.0' },
  kumbakarna: { image: '2/2c/Kumbakarna_Laga.jpg/330px-Kumbakarna_Laga.jpg', file: 'Kumbakarna_Laga.jpg', subject: 'Patung Kumbakarna Laga', author: 'Ya, saya inBaliTimur', license: 'by-sa/2.0' },
  beratan: { image: 'c/c0/Brantan_Bali_Pura-Ulun-Danu-Bratan-01.jpg/330px-Brantan_Bali_Pura-Ulun-Danu-Bratan-01.jpg', file: 'Brantan_Bali_Pura-Ulun-Danu-Bratan-01.jpg', subject: 'Pura Ulun Danu Beratan', author: 'CEphoto, Uwe Aranas', license: 'by-sa/3.0' },
  monas: { image: '2/2c/Tugu_Monas.jpg/330px-Tugu_Monas.jpg', file: 'Tugu_Monas.jpg', subject: 'Monumen Nasional, Jakarta', author: 'Yopiandika', license: 'by-sa/4.0' },
  gedungSate: { image: '7/77/Gedung_Sate_Bandung_Jawa_Barat.jpg/330px-Gedung_Sate_Bandung_Jawa_Barat.jpg', file: 'Gedung_Sate_Bandung_Jawa_Barat.jpg', subject: 'Gedung Sate, Bandung', author: 'RaiyaniM', license: 'by-sa/4.0' },
  rotterdam: { image: 'e/e0/Fort_Rotterdam%2C_Makassar%2C_Indonesia_-_20100227-02.jpg/330px-Fort_Rotterdam%2C_Makassar%2C_Indonesia_-_20100227-02.jpg', file: 'Fort_Rotterdam%2C_Makassar%2C_Indonesia_-_20100227-02.jpg', subject: 'Benteng Fort Rotterdam, Makassar', author: 'Sanko', license: 'by-sa/3.0' },
  fajar: { image: 'c/c8/KA_Fajar_Utama_YK_di_Barat_Stasiun_Kutoarjo.png/330px-KA_Fajar_Utama_YK_di_Barat_Stasiun_Kutoarjo.png', file: 'KA_Fajar_Utama_YK_di_Barat_Stasiun_Kutoarjo.png', subject: 'KA Fajar Utama Yogyakarta', author: 'Haidar Muhana', license: 'by-sa/4.0' },
  sribilah: { image: '5/54/Kereta_api_Sribilah_Premium.jpg/330px-Kereta_api_Sribilah_Premium.jpg', file: 'Kereta_api_Sribilah_Premium.jpg', subject: 'KA Sribilah Premium', author: 'Fadhil Dimas Nabillah', license: 'by-sa/4.0' },
  transnusa: { image: '9/99/TransNusa_Airbus_A320_PK-TLB_Jakarta_2023_%2801%29.jpg/330px-TransNusa_Airbus_A320_PK-TLB_Jakarta_2023_%2801%29.jpg', file: 'TransNusa_Airbus_A320_PK-TLB_Jakarta_2023_%2801%29.jpg', subject: 'Pesawat TransNusa', author: 'Bahnfrend', license: 'by-sa/4.0' },
  train: { image: '4/41/CC_20410_Parahyangan.JPG/330px-CC_20410_Parahyangan.JPG', file: 'CC_20410_Parahyangan.JPG', subject: 'Lokomotif Parahyangan', author: 'Sakurai Midori', license: 'by/3.0' },
  flight: { image: '8/86/Super_Air_Jet_Airbus_A320_PK-SGB_Jakarta_2025_%2801%29.jpg/330px-Super_Air_Jet_Airbus_A320_PK-SGB_Jakarta_2025_%2801%29.jpg', file: 'Super_Air_Jet_Airbus_A320_PK-SGB_Jakarta_2025_%2801%29.jpg', subject: 'Pesawat Super Air Jet', author: 'Bahnfrend', license: 'by-sa/4.0' },
  batik: { image: '8/8b/Batik_air_pk-lum_pushback.jpg/330px-Batik_air_pk-lum_pushback.jpg', file: 'Batik_air_pk-lum_pushback.jpg', subject: 'Pesawat Batik Air', author: 'Rafale20307', license: 'by-sa/4.0' },
  attraction: { image: '0/09/Taman_Sari_Yogyakarta.jpg/330px-Taman_Sari_Yogyakarta.jpg', file: 'Taman_Sari_Yogyakarta.jpg', subject: 'Taman Sari Yogyakarta', author: 'Nanterjen', license: 'by-sa/4.0' },
};

type PhotoKind = 'train' | 'flight' | 'ship' | 'hotel' | 'attraction' | 'culinary';

type Photo = (typeof photos)[keyof typeof photos];

const knownPlaces: [PhotoKind, RegExp, Photo][] = [
  ['attraction', /^(?:patung )?(?:kumbakarna|kumbhakarna) laga$/i, photos.kumbakarna],
  ['attraction', /^(?:pura )?ulun danu (?:beratan|bratan)$/i, photos.beratan],
  ['attraction', /^(?:tugu )?monas$|^monumen nasional$/i, photos.monas],
  ['attraction', /^gedung sate$/i, photos.gedungSate],
  ['attraction', /^(?:benteng )?fort rotterdam$/i, photos.rotterdam],
  ['attraction', /^taman sari yogyakarta$/i, photos.attraction],
  ['attraction', /^(?:pura )?tanah lot$/i, photos.tanahLot],
];

const thumbnailHost = 'https://upload.wikimedia.org/wikipedia/commons/thumb/';

function smallerWikimediaThumbnail(url?: string | null) {
  if (!url || !/^https:\/\/(?:upload|thumb)\.wikimedia\.org\/wikipedia\/commons\/thumb\//.test(url)) return undefined;
  const resized = url.replace(/\/\d+px-([^/]+)$/, '/330px-$1');
  return resized !== url ? resized : undefined;
}

// Tidak ada foto layanan generik: foto kereta/pesawat hanya ditampilkan bila
// benar-benar berasal dari sumber untuk layanan itu ("A harus A").
export function servicePhotoKey(_kind: PhotoKind, _name: string) {
  return undefined;
}

export default function ResultPhoto({
  kind, name, source, className = '',
}: {
  kind: PhotoKind;
  name: string;
  source?: string | null;
  className?: string;
}) {
  const [failed, setFailed] = useState<string[]>([]);
  const exact = knownPlaces.find(([category, pattern]) => category === kind && pattern.test(name.trim()))?.[2];
  const photo = exact;
  const candidates = [
    ...(photo ? [{ url: thumbnailHost + photo.image, credit: photo }] : []),
    ...[source, smallerWikimediaThumbnail(source)].flatMap((url) =>
      url && photoKey(url) ? [{ url, credit: undefined }] : [],
    ),
  ];
  const current = candidates.find(({ url }) => !failed.includes(url));

  if (!current) {
    return (
      <p className={className + ' flex items-center gap-2 text-xs text-zinc-600 dark:text-zinc-300'} data-photo-state="missing">
        <CameraOff aria-hidden="true" size={14} className="shrink-0" />
        {failed.length > 0 ? 'Foto gagal dimuat' : 'Foto belum tersedia'}
      </p>
    );
  }

  const caption = name;
  return (
    <figure className={className} data-result-photo data-photo-kind={kind}>
      <div className="aspect-[16/9] overflow-hidden rounded-xl bg-zinc-100 dark:bg-zinc-800">
        <img
          key={current.url}
          src={current.url}
          alt={caption}
          className="h-full w-full object-cover"
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          data-photo-type="place"
          onError={() => setFailed((previous) => previous.includes(current.url) ? previous : [...previous, current.url])}
        />
      </div>
      {current.credit && (
        <figcaption className="mt-1 text-xs text-zinc-600 dark:text-zinc-300">
          {caption} · <a className="underline" href={'https://commons.wikimedia.org/wiki/File:' + current.credit.file}>{current.credit.author}</a>
          {' · '}<a className="underline" href={'https://creativecommons.org/licenses/' + current.credit.license + '/'}>CC {current.credit.license.replace('/', ' ').toUpperCase()}</a>
        </figcaption>
      )}
    </figure>
  );
}
