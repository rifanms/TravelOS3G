'use client';

import { useEffect, useRef, useState, type ComponentPropsWithoutRef } from 'react';
import { createPortal } from 'react-dom';
import TravelLoading, { type TravelScene } from './TravelLoading';

type BookingLinkProps = ComponentPropsWithoutRef<'a'> & { mode: TravelScene };

export default function BookingLink({ mode, children, onClick, ...props }: BookingLinkProps) {
  const [opening, setOpening] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => {
    if (timer.current !== null) clearTimeout(timer.current);
  }, []);

  return (
    <>
      <a
        {...props}
        onClick={(event) => {
          onClick?.(event);
          if (
            event.defaultPrevented || !props.href || props.href.startsWith('#') ||
            event.metaKey || event.ctrlKey || event.shiftKey || event.altKey
          ) return;

          // Keep the native link activation so the provider opens directly in its own tab.
          setOpening(true);
          if (timer.current !== null) clearTimeout(timer.current);
          timer.current = setTimeout(() => setOpening(false), 3600);
        }}
      >
        {children}
      </a>
      {opening && createPortal(
        <TravelLoading
          mode={mode}
          variant="overlay"
          className="pointer-events-none"
          label="Membuka situs penyedia…"
          detail="Lanjutkan pemesanan di tab penyedia."
        />,
        document.body,
      )}
    </>
  );
}
