import { daysInMonth, toDate, toKey } from './dates';

// Browsers and Node ship the Persian calendar, so no conversion code is needed.
const formatter = new Intl.DateTimeFormat('en-u-ca-persian-nu-latn', { year: 'numeric', month: 'long', day: 'numeric' });

export function jalali(key: string) {
  const found: Record<string, string> = {};
  for (const { type, value } of formatter.formatToParts(toDate(key))) found[type] = value;
  return { day: found.day, month: found.month, year: found.year };
}

/** 2026-12-31 → "10 Dey 1405" */
export function formatJalali(key: string): string {
  const { day, month, year } = jalali(key);
  return `${day} ${month} ${year}`;
}

/** The Jalali months a Gregorian month spans, like "Azar – Dey 1405". */
export function formatJalaliMonth(year: number, month: number): string {
  const first = jalali(toKey(year, month, 1));
  const last = jalali(toKey(year, month, daysInMonth(year, month)));
  return first.year === last.year
    ? `${first.month} – ${last.month} ${last.year}`
    : `${first.month} ${first.year} – ${last.month} ${last.year}`;
}
