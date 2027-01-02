import { api } from '@/shared/lib/api';

export const REPEATS = { '': 'Does not repeat', daily: 'Every day', weekly: 'Every week', monthly: 'Every month', yearly: 'Every year' };

export const UNITS = { daily: 'days', weekly: 'weeks', monthly: 'months', yearly: 'years' };

export type Kind = 'serious' | 'fun';
export const KINDS: Record<Kind, string> = { serious: 'Serious', fun: 'Fun' };

export type EventInput = {
  title: string;
  description: string;
  location: string;
  kind: Kind;
  part_of_date: boolean;
  /** Wall-clock times, YYYY-MM-DDTHH:MM. The end is exclusive. */
  starts_at: string;
  ends_at: string;
  repeat: keyof typeof REPEATS;
  /** 2 means every other day, week, month or year. */
  every: number;
  /** For weekly repeats: 0 is Monday. Empty means only the weekday it starts on. */
  weekdays: number[];
  repeat_until: string | null;
  /** The task this time is for. */
  task: number | null;
};
/** One occurrence. `occurrence` is its start date, which identifies it within a repeating event. */
export type PlanEvent = EventInput & { id: number; occurrence: string; done: boolean; task_name: string | null; task_done: boolean };
export type Scope = 'this' | 'all';

const target = (event: PlanEvent, scope: Scope) => `events/${event.id}/?occurrence=${event.occurrence}&scope=${scope}`;

export const fetchEvents = async (from: string, to: string) =>
  (await api<{ events: PlanEvent[] }>('GET', `events/?from=${from}&to=${to}`)).events;
export const createEvent = (input: EventInput) => api('POST', 'events/', input);
export const updateEvent = (event: PlanEvent, input: EventInput, scope: Scope) => api('PUT', target(event, scope), input);
export const deleteEvent = (event: PlanEvent, scope: Scope) => api('DELETE', target(event, scope));

export const markDone = (event: PlanEvent, done: boolean) =>
  api('PUT', `events/${event.id}/done/?occurrence=${event.occurrence}`, { done });

/** Minutes of done events. */
export type Hours = Record<Kind, number>;
export const fetchHours = async (from: string, to: string) =>
  (await api<{ hours: Record<string, Hours> }>('GET', `hours/?from=${from}&to=${to}`)).hours;

export const sumHours = (days: Record<string, Hours>): Hours => Object.values(days)
  .reduce((sum, day) => ({ serious: sum.serious + day.serious, fun: sum.fun + day.fun }), { serious: 0, fun: 0 });

/** 90 → "1.5", 100 → "1.7" */
export const inHours = (minutes: number) => String(Math.round(minutes / 6) / 10);

// Wall-clock arithmetic. Treating the text as UTC on the way in and out keeps
// daylight-saving changes from moving anything.
const MINUTE = 60_000;
const toMinutes = (stamp: string) => Date.parse(`${stamp}Z`) / MINUTE;
export const addMinutes = (stamp: string, minutes: number) =>
  new Date((toMinutes(stamp) + minutes) * MINUTE).toISOString().slice(0, 16);
export const minutesBetween = (from: string, to: string) => toMinutes(to) - toMinutes(from);

export const DAY = 24 * 60;
/** 0 → "00:00", 1440 → "24:00" */
export const clock = (minutes: number) =>
  `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;

/** 0 is Monday. */
export const weekdayOf = (stamp: string) => (new Date(`${stamp.slice(0, 10)}T00:00Z`).getUTCDay() + 6) % 7;

/** Minutes since midnight. */
export function currentMinute() {
  const time = new Date();
  return time.getHours() * 60 + time.getMinutes();
}
