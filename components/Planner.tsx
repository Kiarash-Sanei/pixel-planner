'use client';

import { Fragment, useCallback, useEffect, useRef, useState, type CSSProperties, type PointerEvent } from 'react';
import { errorText } from '@/lib/api';
import { fetchDatePlans, type DatePlan } from '@/lib/date-plans';
import { formatDay, shiftDay, toDate } from '@/lib/dates';
import { DAY, addMinutes, clock, KINDS, fetchEvents, inHours, layOut, markDone, minutesBetween, updateEvent,
  type EventInput, type Kind, type PlanEvent } from '@/lib/events';
import DateCard from './DateCard';
import EventDialog from './EventDialog';
import { Check } from './icons';
import { useNotices } from './Notices';

const SNAP = 15;
const HOURS = Array.from({ length: 25 }, (_, hour) => hour);
const snap = (minutes: number) => Math.min(DAY, Math.max(0, Math.round(minutes / SNAP) * SNAP));

type Drag = { mode: 'create' | 'move' | 'resize'; event: PlanEvent | null; from: number; start: number; end: number; changed: boolean };
type Editor = { event: PlanEvent | null; initial: EventInput };

const place = (start: number, end: number): CSSProperties => ({ top: `${start / DAY * 100}%`, height: `${(end - start) / DAY * 100}%` });

export default function Planner({ date, isToday }: { date: string; isToday: boolean }) {
  const { notify } = useNotices();
  const [events, setEvents] = useState<PlanEvent[] | null>(null);
  const [datePlan, setDatePlan] = useState<DatePlan | null>(null);
  const [failure, setFailure] = useState('');
  const [editor, setEditor] = useState<Editor | null>(null);
  const [drag, setDrag] = useState<Drag | null>(null);
  const [now, setNow] = useState(currentMinute);
  const grid = useRef<HTMLDivElement>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const suppressClick = useRef(false);
  const requests = useRef(0);
  const midnight = `${date}T00:00`;
  const at = (minutes: number) => addMinutes(midnight, minutes);

  const load = useCallback(async () => {
    const request = ++requests.current;
    try {
      const next = shiftDay(date, 1);
      const [found, dates] = await Promise.all([fetchEvents(date, next), fetchDatePlans(date, next)]);
      if (request !== requests.current) return;
      setEvents(found);
      setDatePlan(dates[date] ?? null);
      setFailure('');
    } catch (error) {
      if (request === requests.current) setFailure(errorText(error));
    }
  }, [date]);

  useEffect(() => {
    load();
    const refresh = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', refresh);
    const timer = setInterval(() => setNow(currentMinute()), 30_000);
    return () => {
      requests.current++;
      document.removeEventListener('visibilitychange', refresh);
      clearInterval(timer);
    };
  }, [load]);

  // Open on the working day rather than midnight.
  useEffect(() => {
    const node = scroller.current;
    if (node) node.scrollTop = node.scrollHeight * ((isToday ? Math.max(0, currentMinute() - 90) : 7 * 60) / DAY);
  }, [isToday]);

  const openNew = (start: number, end: number, change: Partial<EventInput> = {}) => setEditor({
    event: null,
    initial: { title: '', description: '', location: '', color: 'green', kind: 'serious', part_of_date: false, all_day: false,
      starts_at: at(start), ends_at: at(end), repeat: '', repeat_until: null, ...change },
  });
  const openEvent = (event: PlanEvent, change: Partial<EventInput> = {}) => {
    const { id, occurrence, done, ...input } = event;
    setEditor({ event, initial: { ...input, ...change } });
  };

  const minuteAt = (e: { clientY: number }) => {
    const box = grid.current!.getBoundingClientRect();
    return (e.clientY - box.top) / box.height * DAY;
  };

  // Dragging is for mouse and pen. On touch it would fight with scrolling, so a
  // tap creates or opens an event and the form changes its times.
  const begin = (e: PointerEvent, mode: Drag['mode'], event: PlanEvent | null) => {
    suppressClick.current = false;
    if (e.pointerType === 'touch' || e.button !== 0) return;
    e.stopPropagation();
    grid.current!.setPointerCapture(e.pointerId);
    const from = minuteAt(e);
    const start = event ? minutesBetween(midnight, event.starts_at) : Math.min(DAY - SNAP, Math.floor(from / SNAP) * SNAP);
    const end = event ? minutesBetween(midnight, event.ends_at) : start;
    setDrag({ mode, event, from, start, end, changed: false });
  };

  const during = (e: PointerEvent) => {
    if (!drag) return;
    const minute = minuteAt(e);
    if (!drag.changed && Math.abs(minute - drag.from) < 6) return;
    const next = { ...drag, changed: true };
    if (drag.mode === 'move' && drag.event) {
      const original = minutesBetween(midnight, drag.event.starts_at);
      const length = drag.end - drag.start;
      next.start = Math.min(DAY - length, snap(original + minute - drag.from));
      next.end = next.start + length;
    } else if (drag.mode === 'resize') {
      next.end = Math.max(drag.start + SNAP, snap(minute));
    } else {
      // Dragging up from the first point works too.
      const anchor = Math.floor(drag.from / SNAP) * SNAP;
      next.start = Math.min(anchor, snap(minute));
      next.end = Math.max(anchor + SNAP, snap(minute));
    }
    setDrag(next);
  };

  const finish = async () => {
    if (!drag) return;
    setDrag(null);
    // Pointer capture sends the click to the grid, so handle it here instead.
    suppressClick.current = true;
    const { mode, event, start, end, changed } = drag;
    if (mode === 'create') return openNew(start, changed ? end : Math.min(DAY, start + 60));
    if (!event) return;
    if (!changed) return openEvent(event);
    const times = { starts_at: at(start), ends_at: at(end) };
    if (times.starts_at === event.starts_at && times.ends_at === event.ends_at) return;
    // Let the form ask whether to change one event or the series.
    if (event.repeat) return openEvent(event, times);
    setEvents(list => list && list.map(item => (item === event ? { ...item, ...times } : item)));
    try {
      await updateEvent(event, { ...event, ...times }, 'all');
    } catch (error) {
      notify(errorText(error), 6000);
    }
    load();
  };

  const toggleDone = async (event: PlanEvent) => {
    const done = !event.done;
    setEvents(list => list && list.map(item => (item === event ? { ...item, done } : item)));
    try {
      await markDone(event, done);
    } catch (error) {
      notify(errorText(error), 6000);
    }
    load();
  };
  const doneButton = (event: PlanEvent, style?: CSSProperties) => (
    <button type="button" className={`done-button${event.done ? ' is-done' : ''}`} style={style} aria-pressed={event.done}
      aria-label={`Done: ${event.title || '(No title)'}`} title={event.done ? 'Mark as not done' : 'Mark as done'}
      onPointerDown={e => e.stopPropagation()}
      onClick={e => {
        e.stopPropagation();
        toggleDone(event);
      }}><Check /></button>
  );

  const allDay = events?.filter(event => event.all_day) ?? [];
  const blocks = layOut(events?.filter(event => !event.all_day) ?? [], date);

  const minutes = (kind: Kind, onlyDone: boolean) => blocks
    .filter(({ event }) => event.kind === kind && (event.done || !onlyDone))
    .reduce((sum, { start, end }) => sum + end - start, 0);

  return (
    <section className="panel" aria-labelledby="plan-heading">
      <div className="chart-head">
        <h2 id="plan-heading" className="plan-title">Plan for {formatDay(toDate(date))}</h2>
        <button type="button" className="btn-soft" onClick={() => {
          const start = isToday ? Math.min(DAY - 60, Math.ceil(now / 60) * 60) : 9 * 60;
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

      {events && (
        <DateCard date={date} plan={datePlan} onChange={setDatePlan} events={events.filter(event => event.part_of_date)}
          onAddEvent={() => openNew(19 * 60, 21 * 60, { part_of_date: true, kind: 'fun' })} onOpenEvent={event => openEvent(event)} />
      )}

      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}

      <div className="all-day-row">
        <span className="hour-label">All day</span>
        <div className="all-day-list">
          {allDay.map(event => (
            <span key={`${event.id}-${event.occurrence}`} className="all-day-item">
              {doneButton(event)}
              <button type="button" className={`all-day-event event-${event.color}${event.done ? ' done' : ''}`} onClick={() => openEvent(event)}>
                <span dir="auto">{event.title || '(No title)'}</span>
              </button>
            </span>
          ))}
          <button type="button" className="all-day-add" aria-label="Add an all-day event" onClick={() => openNew(0, DAY, { all_day: true })}>+</button>
        </div>
      </div>

      <div ref={scroller} className="plan-scroll">
        <div className="plan-body">
          {HOURS.map(hour => <span key={hour} className="hour-label" style={{ top: `${hour / 24 * 100}%` }}>{clock(hour * 60)}</span>)}
          <div ref={grid} className="plan-grid" aria-label="Day timeline"
            onPointerDown={e => begin(e, 'create', null)} onPointerMove={during} onPointerUp={finish} onPointerCancel={() => setDrag(null)}
            onClick={e => {
              if (suppressClick.current || e.target !== grid.current) return;
              const start = Math.min(DAY - 60, Math.floor(minuteAt(e) / 30) * 30);
              openNew(start, start + 60);
            }}>
            {blocks.map(({ event, start, end, column, columns }) => {
              const moving = drag?.event === event;
              const from = moving ? drag.start : start;
              const to = moving ? drag.end : end;
              // An event that runs into another day has no whole block to drag.
              const whole = event.starts_at >= midnight && event.ends_at <= at(DAY);
              return (
                <Fragment key={`${event.id}-${event.occurrence}`}>
                <button type="button"
                  className={`plan-event event-${event.color}${moving && drag.changed ? ' moving' : ''}${to - from < 45 ? ' short' : ''}${event.done ? ' done' : ''}`}
                  style={{ ...place(from, to), insetInlineStart: `${column / columns * 100}%`, width: `calc(${100 / columns}% - 3px)` }}
                  onPointerDown={e => (whole ? begin(e, 'move', event) : e.stopPropagation())}
                  onClick={e => {
                    e.stopPropagation();
                    if (suppressClick.current && e.detail !== 0) return;
                    openEvent(event);
                  }}>
                  <strong dir="auto">{event.title || '(No title)'}</strong>
                  <span>{clock(from)}–{clock(to)} · {KINDS[event.kind]}{event.repeat && ' ↻'}{event.location && ` · ${event.location}`}</span>
                  {whole && <span className="resize" aria-hidden="true" onPointerDown={e => begin(e, 'resize', event)} />}
                </button>
                {!moving && doneButton(event, { top: `${from / DAY * 100}%`, insetInlineStart: `calc(${(column + 1) / columns * 100}% - 32px)` })}
                </Fragment>
              );
            })}
            {drag?.mode === 'create' && drag.changed && (
              <div className="plan-event event-green moving" style={{ ...place(drag.start, drag.end), width: '100%' }}>
                <span>{clock(drag.start)}–{clock(drag.end)}</span>
              </div>
            )}
            {isToday && <div className="now-line" style={{ top: `${now / DAY * 100}%` }} aria-hidden="true" />}
          </div>
        </div>
      </div>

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

function currentMinute() {
  const time = new Date();
  return time.getHours() * 60 + time.getMinutes();
}
