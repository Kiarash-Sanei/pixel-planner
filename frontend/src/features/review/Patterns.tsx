'use client';

import Link from 'next/link';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useLive } from '@/shared/hooks/useLive';
import { fetchPatterns, type Pattern } from './review';

const ENOUGH = 10;

/** What goes together with the user's mood, each with the days it is based on. */
export default function Patterns() {
  const { data, failure, load } = useLive(fetchPatterns);
  return (
    <section className="panel" aria-labelledby="patterns">
      <h2 id="patterns" className="plan-title">Patterns in the last year</h2>
      <p className="chart-hint">These things happen together. That doesn’t mean one causes the other. Each group needs {ENOUGH} days or events before it is compared.</p>
      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}
      {!data && !failure && <p className="chart-hint" role="status">Loading…</p>}
      <ul className="pattern-list">{data?.map(pattern => <PatternCard key={pattern.key} pattern={pattern} />)}</ul>
    </section>
  );
}

function PatternCard({ pattern: { title, unit, ready, clear, groups } }: { pattern: Pattern }) {
  const calendar = useCalendar();
  const things = unit === 'percent' ? 'events' : 'days';
  return (
    <li className="book-card">
      <div className="chart-head">
        <h3><bdi>{title}</bdi></h3>
        <span className={clear ? 'pattern-badge clear' : 'pattern-badge'}>{clear ? 'Clear difference' : ready ? 'About the same' : 'Not enough yet'}</span>
      </div>
      <dl>
        {groups.map(({ name, count, value }) => (
          <div key={name}>
            <dt>{name} <small>{count} {things}</small></dt>
            <dd>
              <span className="book-bar"><span style={{ width: `${ready && value !== null ? (unit === 'percent' ? value : value / 5 * 100) : 0}%` }} /></span>
              <strong>{ready && value !== null ? (unit === 'percent' ? `${Math.round(value)}%` : value.toFixed(1)) : `${Math.max(0, ENOUGH - count)} more needed`}</strong>
            </dd>
          </div>
        ))}
      </dl>
      {ready && (
        <details>
          <summary>Latest days behind this</summary>
          {groups.map(({ name, days }) => (
            <p key={name} className="pattern-days"><strong>{name}:</strong> {days.map(day => (
              <Link key={day} href={`/${day}/`}>{calendar.full(day)}</Link>
            ))}</p>
          ))}
        </details>
      )}
    </li>
  );
}
