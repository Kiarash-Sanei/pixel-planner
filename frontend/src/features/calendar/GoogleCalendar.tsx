'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import { todayKey } from '@/shared/lib/dates';
import { formatJalali } from '@/shared/lib/jalali';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import Dropdown from '@/shared/ui/Dropdown';
import FormError from '@/shared/ui/FormError';
import { useNotices } from '@/shared/ui/Notices';
import { CHOICES, fetchCalendarLink, googleAddUrl, presetRange, removeCalendarLink, saveCalendarLink,
  type Choice } from './google-link';

/** Button and dialog that subscribe Google Calendar to the events in a range of dates. */
export default function GoogleCalendar() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="btn-soft" onClick={() => setOpen(true)}>Google Calendar</button>
      {open && <LinkDialog onClose={() => setOpen(false)} />}
    </>
  );
}

function LinkDialog({ onClose }: { onClose: () => void }) {
  const { notify } = useNotices();
  const [path, setPath] = useState<string | null>(null);
  const [choice, setChoice] = useState<Choice>('all');
  const [dates, setDates] = useState(() => presetRange('month', todayKey()));
  const { busy, error, run } = useRequest(true);

  useEffect(() => {
    run(async () => {
      const { path, from, to } = await fetchCalendarLink();
      setPath(path);
      if (!path || !from || !to) return;
      setDates({ from, to });
      const same = (['month', 'year'] as const).find(name => {
        const preset = presetRange(name, todayKey());
        return preset.from === from && preset.to === to;
      });
      setChoice(same ?? 'custom');
    });
  }, [run]);

  const choose = (next: Choice) => {
    setChoice(next);
    if (next === 'month' || next === 'year') setDates(presetRange(next, todayKey()));
  };
  const range = choice === 'all' ? null : dates;

  const save = () => run(async () => {
    setPath(await saveCalendarLink(range));
    notify('Dates saved. Google will pick them up within a day.', 5000);
  });

  const add = (event: FormEvent) => {
    event.preventDefault();
    // Opened now, because browsers block tabs opened after waiting for the server.
    const tab = window.open('', '_blank');
    run(async () => {
      try {
        const created = await saveCalendarLink(range);
        setPath(created);
        if (!tab) throw Error('Your browser blocked the new tab. Allow pop-ups for this site, then try again.');
        tab.opener = null;
        tab.location.href = googleAddUrl(created);
      } catch (reason) {
        tab?.close();
        throw reason;
      }
    });
  };

  const copy = () => run(async () => {
    await navigator.clipboard.writeText(`${location.origin}${path}`);
    notify('Link copied');
  });

  const remove = () => run(async () => {
    await removeCalendarLink();
    setPath(null);
    notify('Calendar link turned off');
  });

  return (
    <Dialog title="Google Calendar" onClose={onClose}>
      <form className="form" onSubmit={add}>
        <Dropdown label="Which events?" value={choice} options={CHOICES} onChange={choose} />
        {choice === 'custom' && (
          <div className="form-row">
            <label>From
              <input type="date" required value={dates.from} max={dates.to} onChange={e => setDates({ ...dates, from: e.target.value })} />
            </label>
            <label>To
              <input type="date" required value={dates.to} min={dates.from} onChange={e => setDates({ ...dates, to: e.target.value })} />
            </label>
          </div>
        )}
        {range?.from && range.to && <p className="caption-jalali">{range.from} to {range.to} · {formatJalali(range.from)} to {formatJalali(range.to)}</p>}
        <div>
          <p>Includes events you add later{range && ' within these dates'}. Google opens in a new tab and asks you to confirm.</p>
          <p className="dialog-hint">Google checks for changes by itself, which can take up to a day. Moods, diary and date details are not included.</p>
          <p className="dialog-hint">This uses a secret link. Anyone who has it can read your events, so don&apos;t share it. You can turn it off here.</p>
        </div>
        <FormError>{error}</FormError>
        <div className="dialog-btn-row">
          <button type="submit" className="btn-primary" disabled={busy}>Add to Google Calendar</button>
          {path && <button type="button" className="btn-soft" disabled={busy || (range !== null && !(range.from && range.to))} onClick={save}>Save dates only</button>}
          {path && <button type="button" className="btn-soft" disabled={busy} onClick={copy}>Copy link</button>}
          {path && <ConfirmButton label="Turn off link" confirmLabel="Tap again to turn off" disabled={busy} onConfirm={remove} />}
        </div>
      </form>
    </Dialog>
  );
}
