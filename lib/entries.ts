import { isDateKey, shiftDay } from './dates';
import { sameTag, type Mood } from './moods';

export const MAX_TAGS = 5;
export const MAX_TAG_LENGTH = 20;
export const MAX_NOTE_LENGTH = 140;
const MAX_ENTRIES = 10000;

export type Entry = { mood: Mood; tags: string[]; note: string };
export type Entries = Record<string, Entry>;

export const sameEntry = (a?: Entry, b?: Entry) => JSON.stringify(a) === JSON.stringify(b);

function cleanEntry(raw: unknown): Entry | null {
  if (!raw || typeof raw !== 'object') return null;
  const { mood, tags, note, demo } = raw as Record<string, unknown>;
  // The original app marked its built-in sample data this way. Never load it.
  if (demo) return null;
  const value = Number(mood);
  if (!Number.isInteger(value) || value < 1 || value > 5) return null;

  const kept: string[] = [];
  for (const item of Array.isArray(tags) ? tags : []) {
    if (typeof item !== 'string') continue;
    const tag = item.trim().slice(0, MAX_TAG_LENGTH);
    if (tag && !kept.some(t => sameTag(t, tag))) kept.push(tag);
    if (kept.length === MAX_TAGS) break;
  }
  return {
    mood: value as Mood,
    tags: kept,
    note: typeof note === 'string' ? note.trim().slice(0, MAX_NOTE_LENGTH) : '',
  };
}

/** Accepts a stored record or backup file: `{ entries: {...} }` or a bare date map. */
export function cleanEntries(raw: unknown): Entries {
  const result: Entries = {};
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return result;
  const nested = (raw as { entries?: unknown }).entries;
  const source = nested && typeof nested === 'object' ? nested : raw;
  let count = 0;
  for (const [key, value] of Object.entries(source)) {
    const entry = isDateKey(key) ? cleanEntry(value) : null;
    if (!entry) continue;
    result[key] = entry;
    if (++count === MAX_ENTRIES) break;
  }
  return result;
}

export function streak(entries: Entries, today: string): number {
  // Today still counts as open until it is logged.
  let day = entries[today] ? today : shiftDay(today, -1);
  let length = 0;
  while (entries[day]) {
    length++;
    day = shiftDay(day, -1);
  }
  return length;
}

export function yearStats(entries: Entries, year: number) {
  const counts: Record<Mood, number> = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
  const tags = new Map<string, { tag: string; count: number }>();
  let logged = 0;
  let sum = 0;
  for (const [key, entry] of Object.entries(entries)) {
    if (!key.startsWith(`${year}-`)) continue;
    logged++;
    sum += entry.mood;
    counts[entry.mood]++;
    for (const tag of entry.tags) {
      const id = tag.toLowerCase();
      tags.set(id, { tag, count: (tags.get(id)?.count ?? 0) + 1 });
    }
  }
  let top: { tag: string; count: number } | null = null;
  for (const item of tags.values()) if (!top || item.count > top.count) top = item;
  return {
    counts,
    logged,
    average: logged ? (sum / logged).toFixed(1) : '—',
    topTag: top?.tag ?? null,
  };
}
