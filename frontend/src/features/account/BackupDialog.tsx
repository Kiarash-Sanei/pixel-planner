'use client';

import { useState } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import { api } from '@/shared/lib/api';
import { todayKey } from '@/shared/lib/dates';
import { download } from '@/shared/lib/download';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { useNotices } from '@/shared/ui/Notices';

const PARTS = { moods: 'moods', diary: 'diary days', dates: 'dates', events: 'events', tasks: 'tasks', sleep: 'sleep corrections',
  books: 'books', habits: 'habits', reflections: 'weekly reflections' };
const MAX_BYTES = 4_400_000; // What the server accepts.

type Copy = Record<string, object>;

const saveCopy = async (name: string) =>
  download(new Blob([JSON.stringify(await api<Copy>('GET', 'everything/'))], { type: 'application/json' }), `${name}-${todayKey()}.json`);

/** Downloads everything as one file, and puts such a file back. */
export default function BackupDialog({ onClose }: { onClose: () => void }) {
  const [file, setFile] = useState<{ name: string; data: Copy } | null>(null);
  const { busy, error, setError, run } = useRequest();
  const { notify } = useNotices();

  const read = async (chosen?: File) => {
    setFile(null);
    setError('');
    if (!chosen) return;
    if (chosen.size > MAX_BYTES) return setError('This file is too large to restore here.');
    try {
      const data = JSON.parse(await chosen.text());
      if (data?.app !== 'pixel') throw Error();
      setFile({ name: chosen.name, data });
    } catch {
      setError('Choose a file that was exported from Pixel.');
    }
  };

  const restore = () => file && run(async () => {
    await saveCopy('pixel-before-restore');
    await api('PUT', 'everything/', file.data);
    notify('Restored');
    // Every open part of the page still shows the old data. Wait for the copy to reach the disk.
    setTimeout(() => window.location.reload(), 1200);
  });

  return (
    <Dialog title="Export and restore" onClose={onClose}>
      <section className="dialog-section">
        <h3>Export</h3>
        <p>Download all you’ve written as one file: moods, diary, dates, events, tasks, sleep, books, habits, weekly reflections and your profile. It is not encrypted, so keep it somewhere private.</p>
        <div className="dialog-btn-row">
          <button type="button" className="btn-soft" disabled={busy} onClick={() => run(() => saveCopy('pixel'))}>Export everything</button>
        </div>
      </section>
      <section className="dialog-section">
        <h3>Restore</h3>
        <p>Replaces everything in your account with what is in the file. A copy of what you have now is downloaded first.</p>
        <div className="form">
          <label>File to restore
            <input type="file" accept="application/json,.json" disabled={busy} onChange={event => read(event.target.files?.[0])} />
          </label>
        </div>
        {file && (
          <>
            <p className="dialog-hint">In this file: {Object.entries(PARTS).map(([key, name]) => `${Object.keys(file.data[key] ?? {}).length} ${name}`).join(', ')}.</p>
            <div className="dialog-btn-row">
              <ConfirmButton label="Replace everything" confirmLabel="Tap again to replace all your data" disabled={busy} onConfirm={restore} />
            </div>
          </>
        )}
        <FormError>{error}</FormError>
      </section>
    </Dialog>
  );
}
