import { useSyncExternalStore } from 'react';
import { todayKey } from './dates';
import { cleanEntries, type Entries, type Entry } from './entries';

const APP_ID = 'mood-pixels';
const DATA_KEY = `${APP_ID}.entries.v1`;

type Snapshot = { raw: string | null; entries: Entries; corrupt: boolean };
export type SaveResult = 'ok' | 'conflict' | 'corrupt' | 'failed';

const EMPTY: Snapshot = { raw: null, entries: {}, corrupt: false };
let cache = EMPTY;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach(listener => listener());

function readRaw(): string | null {
  try {
    return localStorage.getItem(DATA_KEY);
  } catch {
    return null;
  }
}

/** localStorage is the source of truth; the parsed copy is reused until it changes. */
function read(): Snapshot {
  const raw = readRaw();
  if (raw === cache.raw) return cache;
  if (raw === null) return (cache = EMPTY);
  try {
    cache = { raw, entries: cleanEntries(JSON.parse(raw)), corrupt: false };
  } catch {
    cache = { raw, entries: {}, corrupt: true };
  }
  return cache;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  // Fires when another tab writes.
  window.addEventListener('storage', listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', listener);
  };
}

export const useEntries = () => useSyncExternalStore(subscribe, read, () => EMPTY);

export const getRaw = readRaw;

/** Put back an exact earlier state, for Undo. */
export function restoreRaw(raw: string | null): boolean {
  try {
    if (raw === null) localStorage.removeItem(DATA_KEY);
    else localStorage.setItem(DATA_KEY, raw);
  } catch {
    return false;
  }
  notify();
  return true;
}

export const replaceEntries = (entries: Entries) =>
  restoreRaw(JSON.stringify({ app: APP_ID, schema: 1, entries }));

export const sameEntry = (a?: Entry, b?: Entry) => JSON.stringify(a) === JSON.stringify(b);

/**
 * Change one day. Other days are re-read from storage, so edits in two tabs
 * merge. `expected` is the entry the edit started from: if the stored one has
 * changed since, the save is refused instead of overwriting it.
 */
export function saveDay(key: string, entry: Entry | null, expected?: Entry): SaveResult {
  const { entries, corrupt } = read();
  if (corrupt) return 'corrupt';
  if (!sameEntry(entries[key], expected)) return 'conflict';
  const next = { ...entries };
  if (entry) next[key] = entry;
  else delete next[key];
  return replaceEntries(next) ? 'ok' : 'failed';
}

export function backupJson(entries: Entries): string {
  return JSON.stringify({ app: APP_ID, schema: 1, exportedAt: new Date().toISOString(), entries }, null, 2);
}

function subscribeToday(listener: () => void) {
  const timer = setInterval(listener, 30_000);
  document.addEventListener('visibilitychange', listener);
  return () => {
    clearInterval(timer);
    document.removeEventListener('visibilitychange', listener);
  };
}

/** Today's key, updated past midnight. Null while prerendering, where no date is right. */
export const useToday = () => useSyncExternalStore<string | null>(subscribeToday, todayKey, () => null);
