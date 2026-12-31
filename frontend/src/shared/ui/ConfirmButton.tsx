'use client';

import { useEffect, useState } from 'react';

const RESET_MS = 4000;

type Props = { label: string; confirmLabel: string; onConfirm: () => void; disabled?: boolean; className?: string };

/** For actions that delete something: the first tap asks, the second one acts. */
export default function ConfirmButton({ label, confirmLabel, onConfirm, disabled, className = 'btn-danger-ghost' }: Props) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const timer = setTimeout(() => setArmed(false), RESET_MS);
    return () => clearTimeout(timer);
  }, [armed]);

  return (
    <button type="button" className={className} disabled={disabled} onClick={() => {
      setArmed(!armed);
      if (armed) onConfirm();
    }}>{armed ? confirmLabel : label}</button>
  );
}
