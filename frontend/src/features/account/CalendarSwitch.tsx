'use client';

import { useState } from 'react';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { errorText } from '@/shared/lib/api';
import { useNotices } from '@/shared/ui/Notices';
import { saveCalendar } from './profile';
import { useSession } from './SessionProvider';

/** Makes the other calendar the main one. */
export default function CalendarSwitch() {
  const { setProfile } = useSession();
  const { notify } = useNotices();
  const { name } = useCalendar();
  const [busy, setBusy] = useState(false);
  const isJalali = name === 'jalali';

  const change = async () => {
    setBusy(true);
    try {
      setProfile(await saveCalendar(isJalali ? 'gregorian' : 'jalali'));
    } catch (error) {
      notify(errorText(error), 6000);
    }
    setBusy(false);
  };

  return (
    <button type="button" className="btn-soft" disabled={busy} title={`Dates are ${isJalali ? 'Jalali' : 'Gregorian'} now`}
      onClick={change}>{isJalali ? 'Switch to Gregorian' : 'Switch to Jalali'}</button>
  );
}
