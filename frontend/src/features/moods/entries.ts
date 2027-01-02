import { shiftDay } from '@/shared/lib/dates';
import { type Mood } from './moods';

export const MAX_TAGS = 5;
export const MAX_TAG_LENGTH = 20;
export const MAX_NOTE_LENGTH = 140;

export type Entry = { mood: Mood; tags: string[]; note: string };
export type Entries = Record<string, Entry>;

export const sameEntry = (a?: Entry, b?: Entry) => JSON.stringify(a) === JSON.stringify(b);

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

/** For the days from `first` until `end`. */
export function yearStats(entries: Entries, first: string, end: string) {
  const counts: Record<Mood, number> = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
  const tags = new Map<string, { tag: string; count: number }>();
  let logged = 0;
  let sum = 0;
  for (const [key, entry] of Object.entries(entries)) {
    if (key < first || key >= end) continue;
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
