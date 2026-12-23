import { Building2, Plane, Ship, TrainFront } from 'lucide-react';

export type TravelMode = 'all' | 'train' | 'flight' | 'ship';

export type TravelScene = TravelMode | 'hotel';

type TravelLoadingProps = {
  /** Moda yang ditampilkan: kereta, pesawat, hotel, atau ketiganya. */
  mode?: TravelScene;
  label?: string;
  detail?: string;
  /** overlay = menutup layar, card = di dalam halaman, inline = kecil di tombol. */
  variant?: 'overlay' | 'card' | 'inline';
  className?: string;
};

const models = {
  train: { label: 'Kereta', parts: ['carriage', 'cab', 'wheel-one', 'wheel-two', 'rail'] },
  flight: { label: 'Pesawat', parts: ['fuselage', 'nose', 'wings', 'tailplane', 'fin'] },
  ship: { label: 'Kapal', parts: ['hull', 'deck', 'bridge', 'funnel'] },
  hotel: { label: 'Hotel', parts: ['tower', 'roof', 'entrance', 'canopy'] },
} as const;

const faces = ['front', 'back', 'left', 'right', 'top', 'bottom'] as const;

function LoadingScene({ mode }: { mode: TravelScene }) {
  const scenes = mode === 'all' ? (['train', 'flight', 'hotel'] as const) : [mode];

  return (
    <div aria-hidden="true" className="travel-scene">
      {scenes.map((scene) => (
        <div className="travel-scene-item" key={scene}>
          <div className="travel-platform" data-travel-mode={scene}>
            <span className="travel-model">
              {models[scene].parts.map((part) => (
                <span className="travel-solid" data-part={part} key={part}>
                  {faces.map((face) => <span data-face={face} key={face} />)}
                </span>
              ))}
            </span>
          </div>
          <span>{models[scene].label}</span>
        </div>
      ))}
    </div>
  );
}

export default function TravelLoading({
  mode = 'all',
  label = 'Sedang memproses…',
  detail,
  variant = 'card',
  className = '',
}: TravelLoadingProps) {
  const showTrain = mode === 'all' || mode === 'train';
  const showPlane = mode === 'all' || mode === 'flight';

  if (variant === 'inline') {
    return (
      <span
        role="status"
        aria-live="polite"
        aria-busy="true"
        className={`inline-flex items-center gap-2 ${className}`}
      >
        <span aria-hidden="true" className="flex items-center gap-1">
          {showPlane && (
            <Plane className="h-4 w-4" />
          )}
          {mode === 'ship' && <Ship className="h-4 w-4" />}
          {mode === 'hotel' && <Building2 className="h-4 w-4" />}
          {showTrain && (
            <TrainFront className="h-4 w-4" />
          )}
        </span>
        {label ? <span className="text-xs font-semibold">{label}</span> : null}
      </span>
    );
  }

  const content = (
    <div className="flex w-full flex-col gap-4">
      <LoadingScene mode={mode} />
      <div className="text-center">
        <p className="text-sm font-bold text-zinc-900 dark:text-white">{label}</p>
        {detail ? (
          <p className="mt-1 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
            {detail}
          </p>
        ) : null}
        <div aria-hidden="true" className="mt-3 flex items-center justify-center gap-1.5">
          <span className="travel-dot" />
          <span className="travel-dot travel-dot-delay-1" />
          <span className="travel-dot travel-dot-delay-2" />
        </div>
      </div>
    </div>
  );

  if (variant === 'overlay') {
    return (
      <div
        role="status"
        aria-live="polite"
        aria-busy="true"
        className={`fixed inset-0 z-[60] flex items-center justify-center travel-scrim p-4 ${className}`}
      >
        <div className="glass-card-3d w-full max-w-md rounded-3xl p-5">
          {content}
        </div>
      </div>
    );
  }

  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      className={`glass-card-3d w-full rounded-3xl p-5 ${className}`}
    >
      {content}
    </div>
  );
}
