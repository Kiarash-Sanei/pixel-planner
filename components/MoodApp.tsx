'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { parts } from '@/lib/dates';
import { cleanEntries, type Entry } from '@/lib/entries';
import { download, yearPoster } from '@/lib/files';
import { asset } from '@/lib/site';
import { backupJson, getRaw, replaceEntries, restoreRaw, saveDay, useEntries, useToday, type SaveResult } from '@/lib/store';
import ChartPanel, { type View } from './ChartPanel';
import HelpDialog from './HelpDialog';
import Logger, { type Draft } from './Logger';

const MAX_IMPORT_BYTES = 2 * 1024 * 1024;
const UNDO_MS = 9000;
const BLANK: Draft = { mood: null, tags: [], note: '' };

const SAVE_ERRORS: Record<Exclude<SaveResult, 'ok'>, string> = {
  conflict: 'Not saved: this day changed in another tab. Copy your note, then reload.',
  corrupt: 'Not saved: the stored data is unreadable. Import a backup or clear all data in Help.',
  failed: 'Not saved: storage is full or unavailable in this browser.',
};

export default function MoodApp() {
  const today = useToday();

  useEffect(() => {
    if (process.env.NODE_ENV !== 'production' || !('serviceWorker' in navigator)) return;
    navigator.serviceWorker.register(asset('/sw.js'), { updateViaCache: 'none' })
      .catch(error => console.warn('Offline cache unavailable', error));
  }, []);

  // The static page is built once, so anything that depends on the date waits for the browser.
  return today ? <Tracker today={today} /> : (
    <main className="shell"><header className="topbar"><div className="brand"><strong>Mood Pixels</strong></div></header></main>
  );
}

function Tracker({ today }: { today: string }) {
  const { entries } = useEntries();
  const [picked, setPicked] = useState<string | null>(null);
  const [view, setView] = useState<View>(() => parts(today));
  // Unsaved edits, with the stored entry they started from.
  const [edit, setEdit] = useState<{ draft: Draft; base?: Entry } | null>(null);
  const [undo, setUndo] = useState<{ message: string; before: string | null; after: string | null } | null>(null);
  const [message, setMessage] = useState('');
  const toast = useRef<HTMLDivElement>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const help = useRef<HTMLDialogElement>(null);
  const file = useRef<HTMLInputElement>(null);

  // A day being edited stays put at midnight; otherwise "today" moves on.
  const [editDay, setEditDay] = useState(today);
  const selected = picked ?? (edit ? editDay : today);
  const saved = entries[selected];
  const value: Draft = edit?.draft ?? saved ?? BLANK;

  const notify = useCallback((text: string, ms = 2200) => {
    setMessage(text);
    // The top layer keeps the toast above the open Help dialog.
    const node = toast.current;
    if (node?.matches(':popover-open')) node.hidePopover();
    node?.showPopover?.();
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => node?.hidePopover?.(), ms);
  }, []);
  useEffect(() => () => clearTimeout(toastTimer.current), []);

  useEffect(() => {
    if (!undo) return;
    const timer = setTimeout(() => setUndo(null), UNDO_MS);
    return () => clearTimeout(timer);
  }, [undo]);

  const report = (result: SaveResult) => {
    if (result !== 'ok') notify(SAVE_ERRORS[result], 6000);
    return result === 'ok';
  };

  const save = (draft: Draft, announce: boolean): boolean => {
    if (!draft.mood) {
      notify('Tap a mood color first.');
      return false;
    }
    const entry: Entry = { mood: draft.mood, tags: draft.tags, note: draft.note.trim() };
    if (!report(saveDay(selected, entry, edit ? edit.base : saved))) {
      setEditDay(selected);
      setEdit({ draft, base: edit ? edit.base : saved });
      return false;
    }
    setEdit(null);
    if (announce) notify('Saved');
    return true;
  };

  const selectDate = (key: string) => {
    if (key > today) return notify('Future dates cannot be logged yet.');
    if (key === selected) return;
    if (edit?.draft.mood && !save(edit.draft, false)) return;
    setEdit(null);
    setPicked(key === today ? null : key);
    setView(parts(key));
  };

  /** Run a destructive change and offer to put the exact previous data back. */
  const undoable = (text: string, change: () => boolean) => {
    const before = getRaw();
    if (!change()) return false;
    setUndo({ message: text, before, after: getRaw() });
    return true;
  };

  const applyUndo = () => {
    if (!undo) return;
    setUndo(null);
    if (getRaw() !== undo.after) return notify('Cannot undo: your entries have changed since.');
    if (!restoreRaw(undo.before)) return report('failed');
    setEdit(null);
    notify('Restored previous state');
  };

  const remove = () => {
    if (undoable('Entry removed', () => report(saveDay(selected, null, saved)))) setEdit(null);
  };

  const clearAll = () => {
    help.current?.close();
    if (getRaw() === null) return notify('There is nothing to clear.');
    if (undoable('All entries cleared', () => restoreRaw(null) || report('failed'))) setEdit(null);
  };

  const importFile = async (source: File) => {
    if (source.size > MAX_IMPORT_BYTES) return notify('File too large (max 2 MB).');
    let incoming;
    try {
      incoming = cleanEntries(JSON.parse(await source.text()));
    } catch {
      return notify('Invalid backup file.');
    }
    const count = Object.keys(incoming).length;
    if (!count) return notify('No entries found in that file.');
    help.current?.close();
    const text = `Imported ${count} ${count === 1 ? 'entry' : 'entries'}`;
    if (undoable(text, () => replaceEntries({ ...entries, ...incoming }) || report('failed'))) setEdit(null);
  };

  const exportJson = () => {
    download(new Blob([backupJson(entries)], { type: 'application/json' }), `mood-pixels-backup-${today}.json`);
    notify('JSON backup downloaded');
  };

  const exportPng = async () => {
    const poster = await yearPoster(entries, view.year, today);
    if (!poster) return notify('This browser could not create the image.');
    download(poster, `mood-pixels-${view.year}.png`);
    notify('Year PNG saved (no private notes)');
  };

  const dataActions = {
    onExportJson: exportJson,
    onExportPng: exportPng,
    onImport: () => file.current?.click(),
  };

  return (
    <>
      <main className="shell">
        <header className="topbar">
          <div className="brand"><strong>Mood Pixels</strong></div>
          <div className="header-actions">
            <button id="help" type="button" aria-label="Help" aria-haspopup="dialog"
              onClick={() => help.current?.showModal()}>?</button>
          </div>
        </header>

        {undo && (
          <div className="undo-bar" role="status">
            <span>{undo.message}</span>
            <button type="button" className="btn-ghost" onClick={applyUndo}>Undo</button>
          </div>
        )}

        <div className="workbench">
          <Logger today={today} date={selected} value={value} saved={Boolean(saved)} dirty={Boolean(edit)}
            onSelectDate={selectDate}
            onEdit={draft => {
              setEditDay(selected);
              setEdit({ draft, base: edit ? edit.base : saved });
            }}
            onSave={save} onRemove={remove} notify={notify} />
          <ChartPanel entries={entries} today={today} selected={selected} view={view}
            onView={setView} onSelect={selectDate} {...dataActions} />
        </div>
      </main>

      <HelpDialog ref={help} {...dataActions} onClearAll={clearAll} />
      <input ref={file} type="file" accept=".json,application/json" hidden
        onChange={e => {
          const source = e.target.files?.[0];
          e.target.value = '';
          if (source) importFile(source);
        }} />
      <div id="toast" ref={toast} popover="manual" role="status">{message}</div>
    </>
  );
}
