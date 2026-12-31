// Dates are local calendar days as YYYY-MM-DD. Never go through toISOString():
// it converts to UTC and shifts late-night entries to the wrong day.

const pad = (n: number) => String(n).padStart(2, '0');

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
export const MIN_YEAR = 1970;
export const MAX_YEAR = 2100;

export const toKey = (year: number, month: number, day: number) => `${year}-${pad(month)}-${pad(day)}`;

export function todayKey(): string {
  const now = new Date();
  return toKey(now.getFullYear(), now.getMonth() + 1, now.getDate());
}

export function isDateKey(key: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(key)) return false;
  const { year, month, day } = parts(key);
  if (year < MIN_YEAR || year > MAX_YEAR || month < 1 || month > 12) return false;
  return day >= 1 && day <= daysInMonth(year, month);
}

export function parts(key: string) {
  const [year, month, day] = key.split('-').map(Number);
  return { year, month, day };
}

export function toDate(key: string): Date {
  const { year, month, day } = parts(key);
  return new Date(year, month - 1, day);
}

export const daysInMonth = (year: number, month: number) => new Date(year, month, 0).getDate();

export function shiftDay(key: string, delta: number): string {
  const date = toDate(key);
  date.setDate(date.getDate() + delta);
  return toKey(date.getFullYear(), date.getMonth() + 1, date.getDate());
}

/** Same day in a nearby month, clamped to that month's length. */
export function shiftMonth(key: string, delta: number): string {
  const { year, month, day } = parts(key);
  const first = new Date(year, month - 1 + delta, 1);
  const y = first.getFullYear();
  const m = first.getMonth() + 1;
  return toKey(y, m, Math.min(day, daysInMonth(y, m)));
}

const format = (options: Intl.DateTimeFormatOptions) => {
  const formatter = new Intl.DateTimeFormat('en', options);
  return (date: Date) => formatter.format(date);
};

export const formatDay = format({ month: 'short', day: 'numeric' });
export const formatWeekday = format({ weekday: 'long' });
export const formatLong = format({ weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
export const formatMonth = format({ year: 'numeric', month: 'long' });
