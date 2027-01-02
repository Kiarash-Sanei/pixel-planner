'use client';

import { Fragment, useEffect, useRef, useState, type CSSProperties, type PointerEvent } from 'react';
import DoneButton from '@/shared/ui/DoneButton';
import { DAY, KINDS, addMinutes, clock, currentMinute, minutesBetween, type PlanEvent } from './events';
import { TASK_DRAG } from './TaskTray';
import type { Block } from './layout';

const SNAP = 15;
const HOURS = Array.from({ length: 25 }, (_, hour) => hour);
const snap = (minutes: number) => Math.min(DAY, Math.max(0, Math.round(minutes / SNAP) * SNAP));

type Drag = { mode: 'create' | 'move' | 'resize'; event: PlanEvent | null; from: number; start: number; end: number; changed: boolean };
type Times = Pick<PlanEvent, 'starts_at' | 'ends_at'>;

type Props = {
  date: string;
  isToday: boolean;
  /** Ignores the pointer until the day's events are here. */
  loading: boolean;
  blocks: Block[];
  /** Minutes from midnight. */
  onCreate: (start: number, end: number) => void;
  onOpen: (event: PlanEvent) => void;
  onMove: (event: PlanEvent, times: Times) => void;
  onToggleDone: (event: PlanEvent) => void;
  /** A task was dropped here. */
  onDropTask: (id: number, start: number) => void;
};

const place = (start: number, end: number): CSSProperties => ({ top: `${start / DAY * 100}%`, height: `${(end - start) / DAY * 100}%` });

/** The day from 00:00 to 24:00. Click or drag to add an event, drag one to move it or change its length. */
export default function Timeline({ date, isToday, loading, blocks, onCreate, onOpen, onMove, onToggleDone, onDropTask }: Props) {
  const [drag, setDrag] = useState<Drag | null>(null);
  const [drop, setDrop] = useState<number | null>(null);
  const [now, setNow] = useState(currentMinute);
  const grid = useRef<HTMLDivElement>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const suppressClick = useRef(false);
  const midnight = `${date}T00:00`;
  const at = (minutes: number) => addMinutes(midnight, minutes);

  useEffect(() => {
    const timer = setInterval(() => setNow(currentMinute()), 30_000);
    return () => clearInterval(timer);
  }, []);

  // Open on the working day rather than midnight.
  useEffect(() => {
    const node = scroller.current;
    if (node) node.scrollTop = node.scrollHeight * ((isToday ? Math.max(0, currentMinute() - 90) : 7 * 60) / DAY);
  }, [isToday]);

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

  const finish = () => {
    if (!drag) return;
    setDrag(null);
    // Pointer capture sends the click to the grid, so handle it here instead.
    suppressClick.current = true;
    const { mode, event, start, end, changed } = drag;
    if (mode === 'create') return onCreate(start, changed ? end : Math.min(DAY, start + 60));
    if (!event) return;
    if (!changed) return onOpen(event);
    const times = { starts_at: at(start), ends_at: at(end) };
    if (times.starts_at !== event.starts_at || times.ends_at !== event.ends_at) onMove(event, times);
  };

  return (
    <div ref={scroller} className="plan-scroll">
      <div className="plan-body">
        {HOURS.map(hour => <span key={hour} className="hour-label" style={{ top: `${hour / 24 * 100}%` }}>{clock(hour * 60)}</span>)}
        <div ref={grid} className="plan-grid" inert={loading} aria-label="Day timeline"
          onPointerDown={e => begin(e, 'create', null)} onPointerMove={during} onPointerUp={finish} onPointerCancel={() => setDrag(null)}
          onDragOver={e => {
            if (!e.dataTransfer.types.includes(TASK_DRAG)) return;
            e.preventDefault();
            const start = Math.min(DAY - 60, Math.max(0, Math.floor(minuteAt(e) / SNAP) * SNAP));
            if (start !== drop) setDrop(start);
          }}
          onDragLeave={e => !grid.current!.contains(e.relatedTarget as Node) && setDrop(null)}
          onDrop={e => {
            const id = Number(e.dataTransfer.getData(TASK_DRAG));
            if (!id || drop === null) return;
            e.preventDefault();
            setDrop(null);
            onDropTask(id, drop);
          }}
          onClick={e => {
            if (suppressClick.current || e.target !== grid.current) return;
            const start = Math.min(DAY - 60, Math.floor(minuteAt(e) / 30) * 30);
            onCreate(start, start + 60);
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
                  className={`plan-event event-${event.kind}${moving && drag.changed ? ' moving' : ''}${to - from < 45 ? ' short' : ''}${event.done ? ' done' : ''}`}
                  style={{ ...place(from, to), insetInlineStart: `${column / columns * 100}%`, width: `calc(${100 / columns}% - 3px)` }}
                  onPointerDown={e => (whole ? begin(e, 'move', event) : e.stopPropagation())}
                  onClick={e => {
                    e.stopPropagation();
                    if (suppressClick.current && e.detail !== 0) return;
                    onOpen(event);
                  }}>
                  <strong dir="auto">{event.title || '(No title)'}</strong>
                  <span>{clock(from)}–{clock(to)} · {KINDS[event.kind]}{event.repeat && ' ↻'}{event.task && ' ☑'}{event.location && ` · ${event.location}`}</span>
                  {whole && <span className="resize" aria-hidden="true" onPointerDown={e => begin(e, 'resize', event)} />}
                </button>
                {!moving && <DoneButton name={event.title || '(No title)'} done={event.done} onToggle={() => onToggleDone(event)} style={{ top: `${from / DAY * 100}%`, insetInlineStart: `calc(${(column + 1) / columns * 100}% - 32px)` }} />}
              </Fragment>
            );
          })}
          {drag?.mode === 'create' && drag.changed && (
            <div className="plan-event event-serious moving" style={{ ...place(drag.start, drag.end), width: '100%' }}>
              <span>{clock(drag.start)}–{clock(drag.end)}</span>
            </div>
          )}
          {drop !== null && (
            <div className="plan-event event-serious moving drop-here" style={{ ...place(drop, drop + 60), width: '100%' }}>
              <span>{clock(drop)}–{clock(drop + 60)}</span>
            </div>
          )}
          {isToday && <div className="now-line" style={{ top: `${now / DAY * 100}%` }} aria-hidden="true" />}
        </div>
      </div>
    </div>
  );
}
