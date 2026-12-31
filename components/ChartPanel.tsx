'use client';

import { useState } from 'react';
import { MIN_YEAR, formatMonth, parts } from '@/lib/dates';
import { streak, yearStats, type Entries } from '@/lib/entries';
import { MOODS, moodLabel, tagLabel, type Mood } from '@/lib/moods';
import { MonthGrid, YearGrid } from './Calendar';
import { ChevronLeft, ChevronRight, Lock } from './icons';

export type View = { year: number; month: number };

type Props = {
  entries: Entries;
  today: string;
  selected: string;
  view: View;
  onView: (view: View) => void;
  onSelect: (key: string) => void;
  onExportJson: () => void;
  onImport: () => void;
  onExportPng: () => void;
};

export default function ChartPanel(props: Props) {
  const { entries, today, selected, view, onView, onSelect } = props;
  const [mode, setMode] = useState<'year' | 'month'>('year');
  const [filter, setFilter] = useState<Mood | null>(null);
  const { year, month } = view;
  const now = parts(today);
  const stats = yearStats(entries, year);
  const entry = entries[selected];
  const grid = { entries, today, selected, year, filter, onSelect };

  // Moving forward a year can land past the current month.
  const go = (y: number, m: number) => onView({ year: y, month: y === now.year ? Math.min(m, now.month) : m });

  const showMonth = () => {
    const day = parts(selected);
    if (day.year === year) onView({ year, month: day.month });
    setMode('month');
  };

  return (
    <section className="panel" aria-labelledby="chart-heading">
      <div className="chart-head">
        <div className="year-nav">
          <button type="button" className="icon-btn" aria-label="Previous year" disabled={year <= MIN_YEAR}
            onClick={() => go(year - 1, month)}><ChevronLeft /></button>
          <h2 id="chart-heading" className="year-title">{year}</h2>
          <button type="button" className="icon-btn" aria-label="Next year" disabled={year >= now.year}
            onClick={() => go(year + 1, month)}><ChevronRight /></button>
        </div>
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
            <strong>{formatMonth(new Date(year, month - 1, 1))}</strong>
            <button type="button" className="icon-btn" aria-label="Next month"
              disabled={year === now.year && month >= now.month}
              onClick={() => (month === 12 ? go(year + 1, 1) : go(year, month + 1))}><ChevronRight /></button>
          </div>
          <MonthGrid {...grid} month={month} />
        </div>
      )}

      <div className="caption-strip" aria-live="polite">
        <strong>{selected}</strong>
        {entry ? (
          <>
            <span className={`swatch swatch-${entry.mood}`} />
            <span>{moodLabel(entry.mood)}</span>
            {entry.tags.map(tag => <span key={tag} className="caption-tag">{tagLabel(tag)}</span>)}
            {entry.note && <span className="caption-muted">— {entry.note}</span>}
          </>
        ) : <span className="caption-muted">No entry yet for this day.</span>}
      </div>

      <div className="stats-strip">
        <Stat value={stats.logged} label="Logged" />
        <Stat value={streak(entries, today)} label="Day streak" />
        <Stat value={stats.average} label="Average" />
        <Stat value={stats.topTag ? tagLabel(stats.topTag) : '—'} label="Top tag" small />
      </div>

      <div className="dist-bar" aria-hidden="true">
        {MOODS.filter(({ value }) => stats.counts[value]).map(({ value }) => (
          <div key={value} className="dist-seg" data-mood={value} style={{ flexGrow: stats.counts[value] }} />
        ))}
      </div>

      <div className="local-bar">
        <div className="local-note"><Lock /><span>Stored 100% locally on this device</span></div>
        <div className="local-actions">
          <button type="button" className="btn-soft-sm" onClick={props.onExportJson}>Export JSON</button>
          <button type="button" className="btn-soft-sm" onClick={props.onImport}>Import JSON</button>
          <button type="button" className="btn-soft-sm" onClick={props.onExportPng}>Year PNG</button>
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
