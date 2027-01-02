import { MAX_YEAR, MIN_YEAR, MONTHS, daysInMonth, formatDay, formatLong, formatMonth, formatWeekday, parts, shiftMonth, toDate, toKey } from './dates';
import { formatJalali, formatJalaliMonth, jalali } from './jalali';

export type CalendarName = 'gregorian' | 'jalali';

/** How dates are shown and how the grids are laid out. Keys stay Gregorian YYYY-MM-DD everywhere. */
export type Calendar = {
  name: CalendarName;
  /** Short names for column heads. */
  months: string[];
  /** The weekday a week starts on. 0 is Monday. */
  weekStart: number;
  minYear: number;
  maxYear: number;
  parts: (key: string) => { year: number; month: number; day: number };
  toKey: (year: number, month: number, day: number) => string;
  daysInMonth: (year: number, month: number) => number;
  /** Same day in a nearby month, clamped to that month's length. */
  shiftMonth: (key: string, delta: number) => string;
  /** "Dec 31" or "10 Dey" */
  day: (key: string) => string;
  /** With the year. */
  full: (key: string) => string;
  /** With the weekday and the year. */
  long: (key: string) => string;
  month: (year: number, month: number) => string;
  /** The same day, month and number of the day in the other calendar. */
  other: (key: string) => string;
  otherMonth: (year: number, month: number) => string;
  otherDay: (key: string) => string;
};

const gregorian: Calendar = {
  name: 'gregorian', months: MONTHS, weekStart: 0, minYear: MIN_YEAR, maxYear: MAX_YEAR,
  parts, toKey, daysInMonth, shiftMonth,
  day: key => formatDay(toDate(key)),
  full: key => `${formatDay(toDate(key))}, ${parts(key).year}`,
  long: key => formatLong(toDate(key)),
  month: (year, month) => formatMonth(toDate(toKey(year, month, 1))),
  other: formatJalali,
  otherMonth: formatJalaliMonth,
  otherDay: key => jalali(key).day,
};

const JALALI_MONTHS = ['Farvardin', 'Ordibehesht', 'Khordad', 'Tir', 'Mordad', 'Shahrivar', 'Mehr', 'Aban', 'Azar', 'Dey', 'Bahman', 'Esfand'];

const jalaliParts = (key: string) => {
  const { year, month, day } = jalali(key);
  return { year: Number(year), month: JALALI_MONTHS.indexOf(month) + 1, day: Number(day) };
};

const newYears = new Map<number, Date>();
/** 1 Farvardin, which is between 19 and 22 March. */
function newYear(year: number): Date {
  let found = newYears.get(year);
  if (!found) {
    const march = [19, 20, 21, 22].find(day => jalaliParts(toKey(year + 621, 3, day)).month === 1)!;
    found = new Date(year + 621, 2, march);
    newYears.set(year, found);
  }
  return found;
}

const jalaliKey = (year: number, month: number, day: number) => {
  const date = new Date(newYear(year));
  date.setDate(date.getDate() + (month - 1) * 31 - Math.max(0, month - 7) + day - 1);
  return toKey(date.getFullYear(), date.getMonth() + 1, date.getDate());
};

const jalaliLength = (year: number, month: number) => {
  if (month < 12) return month <= 6 ? 31 : 30;
  return Math.round((newYear(year + 1).getTime() - newYear(year).getTime()) / 86_400_000) - 336;
};

const jalaliDay = (key: string) => {
  const { day, month } = jalali(key);
  return `${day} ${month}`;
};

const solar: Calendar = {
  // Only the years that lie fully within the ones the app allows.
  name: 'jalali', months: JALALI_MONTHS, weekStart: 5, minYear: MIN_YEAR - 621, maxYear: MAX_YEAR - 622,
  parts: jalaliParts, toKey: jalaliKey, daysInMonth: jalaliLength,
  shiftMonth: (key, delta) => {
    const { year, month, day } = jalaliParts(key);
    const index = year * 12 + month - 1 + delta;
    const y = Math.floor(index / 12);
    const m = index % 12 + 1;
    return jalaliKey(y, m, Math.min(day, jalaliLength(y, m)));
  },
  day: jalaliDay,
  full: formatJalali,
  long: key => `${formatWeekday(toDate(key))}, ${formatJalali(key)}`,
  month: (year, month) => `${JALALI_MONTHS[month - 1]} ${year}`,
  other: gregorian.full,
  otherMonth: (year, month) => {
    const first = parts(jalaliKey(year, month, 1));
    const last = parts(jalaliKey(year, month, jalaliLength(year, month)));
    return first.year === last.year
      ? `${MONTHS[first.month - 1]} – ${MONTHS[last.month - 1]} ${last.year}`
      : `${MONTHS[first.month - 1]} ${first.year} – ${MONTHS[last.month - 1]} ${last.year}`;
  },
  otherDay: key => String(parts(key).day),
};

export const CALENDARS: Record<CalendarName, Calendar> = { gregorian, jalali: solar };
