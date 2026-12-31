'use client';

import { useEffect, useRef, useState } from 'react';
import { errorText } from '@/lib/api';
import { createCalendarLink, fetchCalendarLink, googleAddUrl, removeCalendarLink } from '@/lib/calendar-link';
import { useNotices } from './Notices';

/** Button and dialog that subscribe Google Calendar to every event. */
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
  const dialog = useRef<HTMLDialogElement>(null);
  const [path, setPath] = useState<string | null>(null);
  const [busy, setBusy] = useState(true);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState('');

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(errorText(reason));
    }
    setBusy(false);
  };

  useEffect(() => {
    dialog.current?.showModal();
    run(async () => setPath(await fetchCalendarLink()));
  }, []);

  const add = () => {
    // Opened now, because browsers block tabs opened after waiting for the server.
    const tab = window.open('', '_blank');
    run(async () => {
      try {
        const created = await createCalendarLink();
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

  const remove = () => {
    if (!confirming) return setConfirming(true);
    run(async () => {
      await removeCalendarLink();
      setPath(null);
      setConfirming(false);
      notify('Calendar link turned off');
    });
  };

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="google-title">
      <div className="dialog-head">
        <h2 id="google-title">Google Calendar</h2>
        <button type="button" aria-label="Close" onClick={() => dialog.current?.close()}>×</button>
      </div>
      <p>Adds all your events, including ones you create later. Google opens in a new tab and asks you to confirm.</p>
      <p className="dialog-hint">Google checks for changes by itself, which can take up to a day. Moods, diary and date details are not included.</p>
      <p className="dialog-hint">This uses a secret link. Anyone who has it can read your events, so don&apos;t share it. You can turn it off here.</p>
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="dialog-btn-row">
        <button type="button" className="btn-primary" disabled={busy} onClick={add}>Add to Google Calendar</button>
        {path && <button type="button" className="btn-soft" disabled={busy} onClick={copy}>Copy link</button>}
        {path && (
          <button type="button" className="btn-danger-ghost" disabled={busy} onClick={remove}>
            {confirming ? 'Tap again to turn off' : 'Turn off link'}
          </button>
        )}
      </div>
    </dialog>
  );
}
