import { api } from '@/shared/lib/api';
import { daysInMonth, parts, toKey } from '@/shared/lib/dates';

/** First and last day to include, or null for every event. */
export type Range = { from: string; to: string } | null;
type Link = { path: string | null; from: string | null; to: string | null };

export const CHOICES = { all: 'All events', month: 'This month', year: 'This year', custom: 'Choose dates' };
export type Choice = keyof typeof CHOICES;

export function presetRange(choice: 'month' | 'year', today: string) {
  const { year, month } = parts(today);
  return choice === 'year'
    ? { from: toKey(year, 1, 1), to: toKey(year, 12, 31) }
    : { from: toKey(year, month, 1), to: toKey(year, month, daysInMonth(year, month)) };
}

export const fetchCalendarLink = () => api<Link>('GET', 'calendar/');
export const removeCalendarLink = () => api('DELETE', 'calendar/');
/** Events have no time zone, so the calendar is told to use this device's. */
export const saveCalendarLink = async (range: Range) => (await api<{ path: string }>('POST', 'calendar/', {
  zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
  from: range?.from ?? null,
  to: range?.to ?? null,
})).path;

/** Google's "add this calendar" screen for the link. */
export const googleAddUrl = (path: string) =>
  `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(`webcal://${location.host}${path}`)}`;
