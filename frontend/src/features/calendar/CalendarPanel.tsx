'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import CalendarSwitch from '@/features/account/CalendarSwitch';
import { useSession } from '@/features/account/SessionProvider';
import { streak, yearStats } from '@/features/moods/entries';
import { MOODS, type Mood } from '@/features/moods/moods';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { download } from '@/shared/lib/download';
import { ChevronLeft, ChevronRight, Lock } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import DayCaption from './DayCaption';
import { MonthGrid, YearGrid } from './DayGrids';
import GoogleCalendar from './GoogleCalendar';
import { useYearData } from './useYearData';
import { yearPoster } from './year-poster';
import YearStats from './YearStats';

export default function CalendarPanel({ today }: { today: string }) {
  const { entries } = useSession();
  const { notify } = useNotices();
  const router = useRouter();
  const [mode, setMode] = useState<'year' | 'month'>('year');
  const [filter, setFilter] = useState<Mood | null>(null);
  const calendar = useCalendar();
  const [anchor, setAnchor] = useState(today); // A day in the month on show. Stays when the calendar changes.
  const [moved, setMoved] = useState<string | null>(null);
  const selected = moved ?? today;
  const { year, month } = calendar.parts(anchor);
  const first = calendar.toKey(year, 1, 1);
  const end = calendar.toKey(year + 1, 1, 1);
  const { hours, sleep, dates } = useYearData(first, end);
  const stats = yearStats(entries, first, end);
  const grid = {
    entries, dates, today, selected, year, filter,
    onMove: (key: string) => {
      setMoved(key);
      setAnchor(key);
    },
    onOpen: (key: string) => router.push(`/${key}/`),
  };
  const go = (y: number, m: number) => setAnchor(calendar.toKey(y, m, 1));

  const showMonth = () => {
    const day = calendar.parts(selected);
    if (day.year === year) go(year, day.month);
    setMode('month');
  };

  const exportPng = async () => {
    const poster = await yearPoster(calendar, entries, hours, sleep, year, today);
    if (!poster) return notify('This browser could not create the image.');
    download(poster, `pixel-${year}.png`);
    notify('Year PNG saved (no private notes)');
  };

  return (
    <section className="panel" aria-labelledby="chart-heading">
      <h1 className="sr-only">Mood calendar</h1>
      <div className="chart-head">
        <div className="year-nav">
          <button type="button" className="icon-btn" aria-label="Previous year" disabled={year <= calendar.minYear}
            onClick={() => go(year - 1, month)}><ChevronLeft /></button>
          <h2 id="chart-heading" className="year-title">{year}</h2>
          <button type="button" className="icon-btn" aria-label="Next year" disabled={year >= calendar.maxYear}
            onClick={() => go(year + 1, month)}><ChevronRight /></button>
        </div>
        <button type="button" className="btn-soft" onClick={() => grid.onOpen(today)}>Open today</button>
        <CalendarSwitch />
        <GoogleCalendar />
        <div className="view-switch" role="group" aria-label="Calendar view">
          <button type="button" className={mode === 'year' ? 'seg-btn active' : 'seg-btn'} aria-pressed={mode === 'year'}
            onClick={() => setMode('year')}>Year</button>
          <button type="button" className={mode === 'month' ? 'seg-btn active' : 'seg-btn'} aria-pressed={mode === 'month'}
            onClick={showMonth}>Month</button>
        </div>
      </div>

      <div className="legend-bar" role="group" aria-label="Filter by mood">
        {MOODS.map(({ value, label }) => (
          <button key={value} type="button" className="legend-pill" aria-pressed={filter === value}
            onClick={() => setFilter(filter === value ? null : value)}>
            <span className={`swatch swatch-${value}`} />
            <span>{label}</span>
            <span className="legend-count">{stats.counts[value]}</span>
          </button>
        ))}
        {filter && <button type="button" className="legend-pill" onClick={() => setFilter(null)}>Show all</button>}
      </div>

      {mode === 'year' ? <YearGrid {...grid} /> : (
        <div className="month-view">
          <div className="month-nav">
            <button type="button" className="icon-btn" aria-label="Previous month" disabled={year <= calendar.minYear && month === 1}
              onClick={() => (month === 1 ? go(year - 1, 12) : go(year, month - 1))}><ChevronLeft /></button>
            <strong>{calendar.month(year, month)}<small>{calendar.otherMonth(year, month)}</small></strong>
            <button type="button" className="icon-btn" aria-label="Next month"
              disabled={year >= calendar.maxYear && month === 12}
              onClick={() => (month === 12 ? go(year + 1, 1) : go(year, month + 1))}><ChevronRight /></button>
          </div>
          <MonthGrid {...grid} month={month} />
        </div>
      )}

      <p className="chart-hint">Select a day to set its mood and plan it.</p>
      <DayCaption date={selected} entry={entries[selected]} plan={dates[selected]} hours={hours[selected]} night={sleep[selected]} />
      <YearStats stats={stats} streak={streak(entries, today)} hours={hours} />

      <div className="local-bar">
        <div className="local-note"><Lock /><span>Private to your account</span></div>
        <div className="local-actions">
          <button type="button" className="btn-soft-sm" onClick={exportPng}>Year PNG</button>
        </div>
      </div>
    </section>
  );
}
