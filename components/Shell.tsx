'use client';

import Link from 'next/link';
import { useRef, type ReactNode } from 'react';
import { errorText } from '@/lib/api';
import { todayKey } from '@/lib/dates';
import { cleanEntries } from '@/lib/entries';
import { backupJson, download } from '@/lib/files';
import HelpDialog from './HelpDialog';
import { useNotices } from './Notices';
import { useSession } from './Session';

const MAX_IMPORT_BYTES = 2 * 1024 * 1024;

/** Header, account actions and Help, around every page. */
export default function Shell({ children }: { children: ReactNode }) {
  const { username, entries, mergeAll, replaceAll, logOut } = useSession();
  const { notify, offerUndo } = useNotices();
  const help = useRef<HTMLDialogElement>(null);

  const attempt = async (work: () => Promise<unknown>) => {
    try {
      await work();
    } catch (error) {
      notify(errorText(error), 6000);
    }
  };

  const clearAll = () => attempt(async () => {
    help.current?.close();
    if (!Object.keys(entries).length) return notify('There are no moods to clear.');
    await replaceAll({});
    offerUndo('All moods cleared', () => mergeAll(entries));
  });

  const importFile = (source: File) => attempt(async () => {
    if (source.size > MAX_IMPORT_BYTES) return notify('File too large (max 2 MB).');
    let incoming;
    try {
      incoming = cleanEntries(JSON.parse(await source.text()));
    } catch {
      return notify('Invalid backup file.');
    }
    const count = Object.keys(incoming).length;
    if (!count) return notify('No moods found in that file.');
    await mergeAll(incoming);
    help.current?.close();
    offerUndo(`Imported ${count} ${count === 1 ? 'mood' : 'moods'}`, () => replaceAll(entries));
  });

  const exportJson = () => {
    download(new Blob([backupJson(entries)], { type: 'application/json' }), `mood-pixels-backup-${todayKey()}.json`);
    notify('JSON backup downloaded');
  };

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand"><Link href="/">Mood Pixels</Link></div>
        <div className="header-actions">
          <button type="button" className="btn-soft" onClick={() => attempt(logOut)} title={`Logged in as ${username}`}>Log out</button>
          <button id="help" type="button" aria-label="Help" aria-haspopup="dialog" onClick={() => help.current?.showModal()}>?</button>
        </div>
      </header>
      {children}
      <HelpDialog ref={help} onExportJson={exportJson} onImport={importFile} onClearAll={clearAll} />
    </main>
  );
}
