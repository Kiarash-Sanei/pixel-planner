'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useSession } from '@/features/account/SessionProvider';
import { streak, yearStats } from '@/features/moods/entries';
import { MOODS, moodLabel, tagLabel, type Mood } from '@/features/moods/moods';
import { fetchDatePlans, type DatePlan } from '@/features/planner/date-plans';
import { fetchHours, inHours, type Hours } from '@/features/planner/events';
import { errorText } from '@/shared/lib/api';
import { MAX_YEAR, MIN_YEAR, formatMonth, parts } from '@/shared/lib/dates';
import { formatJalali, formatJalaliMonth } from '@/shared/lib/jalali';
import { ChevronLeft, ChevronRight, Lock } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import { MonthGrid, YearGrid } from './DayGrids';
import GoogleCalendar from './GoogleCalendar';
import { download, yearPoster } from './year-poster';

export default function ChartPanel({ today }: { today: string }) {
  const { entries } = useSession();
  const { notify } = useNotices();
  const router = useRouter();
  const [mode, setMode] = useState<'year' | 'month'>('year');
  const [filter, setFilter] = useState<Mood | null>(null);
  const [view, setView] = useState(() => parts(today));
  const [moved, setMoved] = useState<string | null>(null);
  const selected = moved ?? today;
  const { year, month } = view;
  const [hours, setHours] = useState<Record<string, Hours>>({});
  const [dates, setDates] = useState<Record<string, DatePlan>>({});
  useEffect(() => {
    let current = true;
    setHours({});
    setDates({});
    // Wait a moment, so clicking through years doesn't fetch each one.
    const timer = setTimeout(() => {
      const range = [`${year}-01-01`, `${year + 1}-01-01`] as const;
      Promise.all([fetchHours(...range), fetchDatePlans(...range)])
        .then(([foundHours, foundDates]) => {
          if (!current) return;
          setHours(foundHours);
          setDates(foundDates);
        })
        .catch(error => current && notify(errorText(error), 6000));
    }, 150);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [year, notify]);
  const total = (kind: keyof Hours) => Object.values(hours).reduce((sum, day) => sum + day[kind], 0);
  const stats = yearStats(entries, year);
  const entry = entries[selected];
  const grid = {
    entries, dates, today, selected, year, filter,
    onMove: (key: string) => {
      setMoved(key);
      setView(parts(key));
    },
    onOpen: (key: string) => router.push(`/${key}/`),
  };
  const go = (y: number, m: number) => setView({ year: y, month: m, day: 1 });

  const showMonth = () => {
    const day = parts(selected);
    if (day.year === year) go(year, day.month);
    setMode('month');
  };

  const exportPng = async () => {
    const poster = await yearPoster(entries, hours, year, today);
    if (!poster) return notify('This browser could not create the image.');
    download(poster, `mood-pixels-${year}.png`);
    notify('Year PNG saved (no private notes)');
  };

  return (
    <section className="panel" aria-labelledby="chart-heading">
      <h1 className="sr-only">Mood calendar</h1>
      <div className="chart-head">
        <div className="year-nav">
          <button type="button" className="icon-btn" aria-label="Previous year" disabled={year <= MIN_YEAR}
            onClick={() => go(year - 1, month)}><ChevronLeft /></button>
          <h2 id="chart-heading" className="year-title">{year}</h2>
          <button type="button" className="icon-btn" aria-label="Next year" disabled={year >= MAX_YEAR}
            onClick={() => go(year + 1, month)}><ChevronRight /></button>
        </div>
        <button type="button" className="btn-soft" onClick={() => grid.onOpen(today)}>Open today</button>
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
            <button type="button" className="icon-btn" aria-label="Previous month" disabled={year <= MIN_YEAR && month === 1}
              onClick={() => (month === 1 ? go(year - 1, 12) : go(year, month - 1))}><ChevronLeft /></button>
            <strong>{formatMonth(new Date(year, month - 1, 1))}<small>{formatJalaliMonth(year, month)}</small></strong>
            <button type="button" className="icon-btn" aria-label="Next month"
              disabled={year >= MAX_YEAR && month === 12}
              onClick={() => (month === 12 ? go(year + 1, 1) : go(year, month + 1))}><ChevronRight /></button>
          </div>
          <MonthGrid {...grid} month={month} />
        </div>
      )}

      <p className="chart-hint">Select a day to set its mood and plan it.</p>
      <div className="caption-strip" aria-live="polite">
        <strong>{selected}</strong>
        <span className="caption-jalali">{formatJalali(selected)}</span>
        {entry ? (
          <>
            <span className={`swatch swatch-${entry.mood}`} />
            <span>{moodLabel(entry.mood)}</span>
            {entry.tags.map(tag => <span key={tag} className="caption-tag">{tagLabel(tag)}</span>)}
            {entry.note && <span className="caption-muted">— {entry.note}</span>}
          </>
        ) : <span className="caption-muted">No mood logged.</span>}
        {dates[selected] && <span className="caption-date">♥ Date with <bdi>{dates[selected].person}</bdi></span>}
        {hours[selected] && (
          <span className="caption-muted">{inHours(hours[selected].serious)}h serious · {inHours(hours[selected].fun)}h fun</span>
        )}
      </div>

      <div className="stats-strip">
        <Stat value={stats.logged} label="Logged" />
        <Stat value={streak(entries, today)} label="Day streak" />
        <Stat value={stats.average} label="Average" />
        <Stat value={stats.topTag ? tagLabel(stats.topTag) : '—'} label="Top tag" small />
        <Stat value={`${inHours(total('serious'))}h`} label="Serious done" />
        <Stat value={`${inHours(total('fun'))}h`} label="Fun done" />
      </div>

      <div className="dist-bar" aria-hidden="true">
        {MOODS.filter(({ value }) => stats.counts[value]).map(({ value }) => (
          <div key={value} className="dist-seg" data-mood={value} style={{ flexGrow: stats.counts[value] }} />
        ))}
      </div>

      <div className="local-bar">
        <div className="local-note"><Lock /><span>Private to your account</span></div>
        <div className="local-actions">
          <button type="button" className="btn-soft-sm" onClick={exportPng}>Year PNG</button>
        </div>
      </div>
    </section>
  );
}

function Stat({ value, label, small }: { value: string | number; label: string; small?: boolean }) {
  return (
    <div className="stat-box">
      <span className={small ? 'stat-num stat-top' : 'stat-num'}>{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}
