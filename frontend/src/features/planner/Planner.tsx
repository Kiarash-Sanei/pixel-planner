'use client';

import { useState } from 'react';
import SleepRow from '@/features/sleep/SleepRow';
import { formatDay, toDate } from '@/shared/lib/dates';
import { Heart } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import DateCard from './DateCard';
import EventDialog from './EventDialog';
import { DAY, KINDS, addMinutes, currentMinute, inHours, type EventInput, type Kind, type PlanEvent } from './events';
import { layOut } from './layout';
import Timeline from './Timeline';
import { useDayPlan } from './useDayPlan';

type Editor = { event: PlanEvent | null; initial: EventInput };

/** One day's plan: hours, date, timeline and the event form. Give it `key={date}`. */
export default function Planner({ date, isToday, isFuture }: { date: string; isToday: boolean; isFuture: boolean }) {
  const { notify } = useNotices();
  const { events, night, datePlan, setDatePlan, failure, load, setTimes, toggleDone } = useDayPlan(date);
  const [editor, setEditor] = useState<Editor | null>(null);
  const at = (minutes: number) => addMinutes(`${date}T00:00`, minutes);

  const openNew = (start: number, end: number, change: Partial<EventInput> = {}) => setEditor({
    event: null,
    initial: { title: '', description: '', location: '', kind: 'serious', part_of_date: false,
      starts_at: at(start), ends_at: at(end), repeat: '', repeat_until: null, ...change },
  });
  const openEvent = (event: PlanEvent, change: Partial<EventInput> = {}) => {
    const { id, occurrence, done, ...input } = event;
    setEditor({ event, initial: { ...input, ...change } });
  };

  const blocks = layOut(events ?? [], date);

  const minutes = (kind: Kind, onlyDone: boolean) => blocks
    .filter(({ event }) => event.kind === kind && (event.done || !onlyDone))
    .reduce((sum, { start, end }) => sum + end - start, 0);

  return (
    <section className="panel" aria-labelledby="plan-heading">
      <div className="chart-head">
        <h2 id="plan-heading" className="plan-title">Plan for {formatDay(toDate(date))}</h2>
        <button type="button" className="btn-soft" onClick={() => {
          const start = isToday ? Math.min(DAY - 60, Math.ceil(currentMinute() / 60) * 60) : 9 * 60;
          openNew(start, start + 60);
        }}>+ New event</button>
      </div>

      <div className="hours-row">
        {(Object.keys(KINDS) as Kind[]).map(kind => (
          <span key={kind} className={`hours-${kind}`}>
            <strong>{KINDS[kind]}</strong> {inHours(minutes(kind, true))}h done of {inHours(minutes(kind, false))}h
          </span>
        ))}
      </div>
      {events && !isFuture && <SleepRow date={date} night={night} onChange={load} />}

      {events ? (
        <DateCard date={date} plan={datePlan} onChange={setDatePlan} events={events.filter(event => event.part_of_date)}
          onAddEvent={() => openNew(19 * 60, 21 * 60, { part_of_date: true, kind: 'fun' })} onOpenEvent={openEvent} />
      ) : (
        // Holds the card's place, so the timeline doesn't move once the day arrives.
        <button type="button" className="btn-soft-sm date-start" disabled><Heart /> Make this a date</button>
      )}

      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}

      <Timeline date={date} isToday={isToday} loading={!events} blocks={blocks} onCreate={openNew} onOpen={openEvent} onToggleDone={toggleDone}
        // Let the form ask whether to change one event or the series.
        onMove={(event, times) => (event.repeat ? openEvent(event, times) : setTimes(event, times))} />

      {editor && (
        <EventDialog event={editor.event} initial={editor.initial} onDate={datePlan !== null} onClose={() => setEditor(null)}
          onDone={message => {
            setEditor(null);
            notify(message);
            load();
          }} />
      )}
    </section>
  );
}
