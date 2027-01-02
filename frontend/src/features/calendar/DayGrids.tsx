'use client';

import { useEffect, useRef, type KeyboardEvent } from 'react';
import type { Entries } from '@/features/moods/entries';
import { moodLabel, tagLabel, type Mood } from '@/features/moods/moods';
import type { DatePlan } from '@/features/planner/date-plans';
import { weekdayOf } from '@/features/planner/events';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { WEEKDAYS, isDateKey, shiftDay } from '@/shared/lib/dates';

type Props = {
  entries: Entries;
  dates: Record<string, DatePlan>;
  today: string;
  selected: string;
  year: number;
  filter: Mood | null;
  onMove: (key: string) => void;
  onOpen: (key: string) => void;
};

/** Behavior shared by both views: one tab stop, arrow keys, state classes and labels. */
function useDayCells({ entries, dates, today, selected, filter, onMove, onOpen }: Props, fallback: string,
  moves: Record<string, (key: string) => string>) {
  const calendar = useCalendar();
  const grid = useRef<HTMLDivElement>(null);
  const moved = useRef(false);

  useEffect(() => {
    if (!moved.current) return;
    moved.current = false;
    grid.current?.querySelector<HTMLElement>(`[data-date="${selected}"]`)?.focus({ preventScroll: true });
  }, [selected]);

  const cell = (key: string, base: string, tabStop: boolean) => {
    const entry = entries[key];
    const future = key > today;
    const className = [
      base,
      future && 'future',
      !future && filter && entry?.mood !== filter && 'dimmed',
      dates[key] && 'is-date',
      key === today && 'today',
      key === selected && 'selected',
    ].filter(Boolean).join(' ');
    const name = `${calendar.full(key)} · ${calendar.other(key)}`;
    const label = [
      name,
      entry ? moodLabel(entry.mood) : 'No mood logged',
      entry?.tags.map(tagLabel).join(', '),
      dates[key] && `Date with ${dates[key].person}`,
    ].filter(Boolean).join(' · ');
    return {
      role: 'gridcell',
      className,
      title: label,
      'aria-label': label,
      'aria-selected': key === selected,
      'data-date': key,
      'data-mood': entry?.mood,
      tabIndex: tabStop ? 0 : -1,
      onClick: () => onOpen(key),
      onKeyDown: (event: KeyboardEvent) => {
        const open = event.key === 'Enter' || event.key === ' ';
        const target = moves[event.key]?.(key);
        if (!open && !target) return;
        event.preventDefault();
        if (open) return onOpen(key);
        if (!target || !isDateKey(target)) return;
        moved.current = target !== selected;
        onMove(target);
      },
    };
  };

  return { grid, cell: (key: string, base: string, visible: boolean) => cell(key, base, key === (visible ? selected : fallback)) };
}

export function YearGrid(props: Props) {
  const { year, selected } = props;
  const calendar = useCalendar();
  const { grid, cell } = useDayCells(props, calendar.toKey(year, 1, 1), {
    ArrowUp: key => shiftDay(key, -1),
    ArrowDown: key => shiftDay(key, 1),
    ArrowLeft: key => calendar.shiftMonth(key, -1),
    ArrowRight: key => calendar.shiftMonth(key, 1),
  });
  const visible = calendar.parts(selected).year === year;

  return (
    <div ref={grid} className="year-view pixel-grid" role="grid" aria-label={`Year in Pixels, ${year}`}>
      <div className="grid-row" role="row">
        <div className="pg-corner" aria-hidden="true" />
        {calendar.months.map(month => <div key={month} className="pg-month" role="columnheader" title={month}>{month.slice(0, 3)}</div>)}
      </div>
      {Array.from({ length: 31 }, (_, i) => i + 1).map(day => (
        <div key={day} className="grid-row" role="row">
          <div className="pg-day" aria-hidden="true">{day === 1 || day % 5 === 0 || day === 31 ? day : ''}</div>
          {calendar.months.map((name, i) => day > calendar.daysInMonth(year, i + 1)
            ? <div key={name} className="pixel invalid" aria-hidden="true" />
            : <div key={name} {...cell(calendar.toKey(year, i + 1, day), 'pixel', visible)} />)}
        </div>
      ))}
    </div>
  );
}

export function MonthGrid({ month, ...props }: Props & { month: number }) {
  const { year, selected, entries } = props;
  const calendar = useCalendar();
  const first = calendar.toKey(year, month, 1);
  const { grid, cell } = useDayCells(props, first, {
    ArrowUp: key => shiftDay(key, -7),
    ArrowDown: key => shiftDay(key, 7),
    ArrowLeft: key => shiftDay(key, -1),
    ArrowRight: key => shiftDay(key, 1),
  });
  const chosen = calendar.parts(selected);
  const visible = chosen.year === year && chosen.month === month;
  const offset = (weekdayOf(first) - calendar.weekStart + 7) % 7;
  const total = calendar.daysInMonth(year, month);
  const weeks = Array.from({ length: Math.ceil((offset + total) / 7) }, (_, week) =>
    Array.from({ length: 7 }, (_, i) => week * 7 + i - offset + 1));

  return (
    <div ref={grid} className="month-grid" role="grid" aria-label="Monthly mood calendar">
      <div className="grid-row" role="row">
        {[...WEEKDAYS.slice(calendar.weekStart), ...WEEKDAYS.slice(0, calendar.weekStart)].map(name => <div key={name} className="mg-dow" role="columnheader">{name}</div>)}
      </div>
      {weeks.map(week => (
        <div key={week[0]} className="grid-row" role="row">
          {week.map(day => {
            if (day < 1 || day > total) return <div key={day} className="mg-pad" aria-hidden="true" />;
            const key = calendar.toKey(year, month, day);
            const entry = entries[key];
            return (
              <div key={day} {...cell(key, 'mg-cell', visible)}>
                <span>{day}</span>
                <span className="mg-jalali">{calendar.otherDay(key)}</span>
                {entry && (entry.note || entry.tags.length > 0) && <span className="mg-dot" aria-hidden="true" />}
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}
