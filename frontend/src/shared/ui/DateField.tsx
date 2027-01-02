'use client';

import { useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent } from 'react';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { MAX_YEAR, MIN_YEAR, WEEKDAYS, isDateKey, shiftDay, toDate, todayKey } from '@/shared/lib/dates';
import { ChevronDown, ChevronLeft, ChevronRight } from './icons';

const HOURS = Array.from({ length: 24 }, (_, hour) => hour);
const MINUTES = Array.from({ length: 12 }, (_, step) => step * 5);
const GAP = 6;
const pad = (number: number) => String(number).padStart(2, '0');

type Props = {
  label: string;
  /** A day like 2026-12-31, or with `time` 2026-12-31T14:30. Empty for none. */
  value: string;
  onChange: (value: string) => void;
  time?: boolean;
  /** The first and last day that can be chosen. */
  min?: string;
  max?: string;
  /** Offer to leave it empty. */
  optional?: boolean;
  /** Show only a link with the label instead of a field. */
  link?: boolean;
};

/** A date, or a date and time, chosen from a calendar in the site's own style. */
export default function DateField({ label, value, onChange, time, min, max, optional, link }: Props) {
  const id = useId();
  const button = useRef<HTMLButtonElement>(null);
  const popup = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const calendar = useCalendar();
  const day = value.slice(0, 10);
  const shown = day ? `${calendar.full(day)}${time ? ` · ${value.slice(11, 16)}` : ''}` : 'Not set';

  // Before the effects inside it, which move the focus and scroll the lists.
  useLayoutEffect(() => {
    const box = popup.current;
    if (!open || !box) return;
    box.showPopover();
    const place = () => {
      const from = button.current!.getBoundingClientRect();
      const { offsetWidth: width, offsetHeight: height } = box;
      const below = from.bottom + GAP;
      const top = below + height <= window.innerHeight - GAP ? below : from.top - height - GAP;
      box.style.top = `${Math.max(GAP, Math.min(top, window.innerHeight - height - GAP))}px`;
      box.style.left = `${Math.max(GAP, Math.min(from.left, window.innerWidth - width - GAP))}px`;
    };
    place();
    window.addEventListener('resize', place);
    return () => window.removeEventListener('resize', place);
  }, [open]);

  const close = () => {
    popup.current?.hidePopover();
    button.current?.focus();
  };

  const field = (
    <button ref={button} type="button" className={link ? 'mini-link' : 'dropdown-button'} aria-haspopup="dialog" aria-expanded={open}
      aria-labelledby={link ? undefined : `${id}-label ${id}-value`}
      // The press that opens it must not also be the one that closes it.
      onPointerDown={event => open && event.preventDefault()} onClick={() => (open ? close() : setOpen(true))}>
      {link ? label : <><span id={`${id}-value`} className={day ? undefined : 'date-none'}>{shown}</span><ChevronDown /></>}
    </button>
  );
  const opened = open && (
    <div ref={popup} popover="auto" role="dialog" aria-label={label} className="menu date-popup"
      onKeyDown={event => {
        if (event.key !== 'Escape') return;
        event.preventDefault(); // Or the dialog behind it closes too.
        close();
      }}
      onToggle={event => event.newState === 'closed' && setOpen(false)}>
      <Days value={value} time={time} min={min} max={max} optional={optional} onChange={onChange} onClose={close} />
    </div>
  );

  if (link) return <>{field}{opened}</>;
  return (
    <div className="dropdown">
      <span id={`${id}-label`} className="dropdown-label">{label}</span>
      {field}
      {opened}
    </div>
  );
}

type DaysProps = Pick<Props, 'value' | 'onChange' | 'time' | 'min' | 'max' | 'optional'> & { onClose: () => void };

function Days({ value, onChange, time, min = `${MIN_YEAR}-01-01`, max = `${MAX_YEAR}-12-31`, optional, onClose }: DaysProps) {
  const calendar = useCalendar();
  const today = todayKey();
  const chosen = value.slice(0, 10);
  const clock = value.slice(11, 16) || '09:00';
  const within = (key: string) => (key < min ? min : key > max ? max : key);
  const [current, setCurrent] = useState(within(chosen || today)); // The day the arrow keys are on.
  const grid = useRef<HTMLDivElement>(null);
  const moved = useRef(true); // Focus follows the arrow keys, not the month buttons.

  useEffect(() => {
    if (moved.current) grid.current?.querySelector<HTMLElement>('[tabindex="0"]')?.focus({ preventScroll: true });
    moved.current = false;
  }, [current]);

  const { year, month } = calendar.parts(current);
  const first = calendar.toKey(year, month, 1);
  const blanks = (toDate(first).getDay() + 6 - calendar.weekStart) % 7;
  const days = Array.from({ length: calendar.daysInMonth(year, month) }, (_, index) => shiftDay(first, index));

  const pick = (key: string) => {
    onChange(time ? `${key}T${clock}` : key);
    setCurrent(key);
    if (!time) onClose();
  };
  const turn = (months: number) => setCurrent(within(calendar.shiftMonth(current, months)));
  const onKeyDown = (event: KeyboardEvent) => {
    const steps: Record<string, () => string> = {
      ArrowLeft: () => shiftDay(current, -1), ArrowRight: () => shiftDay(current, 1),
      ArrowUp: () => shiftDay(current, -7), ArrowDown: () => shiftDay(current, 7),
      PageUp: () => calendar.shiftMonth(current, event.shiftKey ? -12 : -1), PageDown: () => calendar.shiftMonth(current, event.shiftKey ? 12 : 1),
      Home: () => first, End: () => days[days.length - 1],
    };
    if (!steps[event.key]) return;
    event.preventDefault();
    moved.current = true;
    setCurrent(within(steps[event.key]()));
  };
  const allowed = (key: string) => isDateKey(key) && key >= min && key <= max;

  return (
    <>
      <div className="date-popup-main">
        <div>
          <div className="date-popup-head">
            <button type="button" aria-label="Previous month" disabled={first <= min} onClick={() => turn(-1)}><ChevronLeft /></button>
            <div aria-live="polite"><strong>{calendar.month(year, month)}</strong><small>{calendar.otherMonth(year, month)}</small></div>
            <button type="button" aria-label="Next month" disabled={days[days.length - 1] >= max} onClick={() => turn(1)}><ChevronRight /></button>
          </div>
          <div ref={grid} className="date-popup-grid" role="group" aria-label="Days" onKeyDown={onKeyDown}>
            {[...WEEKDAYS.slice(calendar.weekStart), ...WEEKDAYS.slice(0, calendar.weekStart)].map(name => <span key={name} aria-hidden="true">{name.slice(0, 2)}</span>)}
            {days.map((key, index) => (
              <button key={key} type="button" tabIndex={key === current ? 0 : -1} disabled={!allowed(key)}
                style={index ? undefined : { gridColumnStart: blanks + 1 }} className={key === today ? 'is-today' : undefined}
                aria-label={calendar.long(key)} aria-pressed={key === chosen} onClick={() => pick(key)}>{index + 1}</button>
            ))}
          </div>
        </div>
        {time && <Clock value={clock} onChange={next => onChange(`${chosen || current}T${next}`)} />}
      </div>
      <div className="date-popup-foot">
        {allowed(today) && <button type="button" className="mini-link" onClick={() => pick(today)}>Today</button>}
        {optional && chosen && (
          <button type="button" className="mini-link" onClick={() => {
            onChange('');
            onClose();
          }}>Clear</button>
        )}
        {time && <button type="button" className="btn-primary" onClick={onClose}>Done</button>}
      </div>
    </>
  );
}

/** Hours and minutes to tap, and a field for any other minute. */
function Clock({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  const [typed, setTyped] = useState<string | null>(null);
  const columns = useRef<HTMLDivElement>(null);
  const [hour, minute] = value.split(':').map(Number);

  useEffect(() => {
    // Only the lists may scroll, so not scrollIntoView.
    columns.current?.querySelectorAll<HTMLElement>('[aria-pressed="true"]').forEach(item => {
      item.parentElement!.scrollTop = item.offsetTop - item.parentElement!.clientHeight / 2 + item.offsetHeight / 2;
    });
  }, [value]);

  const type = (text: string) => {
    setTyped(text);
    const found = /^(\d{1,2}):?(\d{2})$/.exec(text.trim());
    if (found && Number(found[1]) < 24 && Number(found[2]) < 60) onChange(`${pad(Number(found[1]))}:${found[2]}`);
  };

  return (
    <div className="date-popup-clock">
      <input type="text" inputMode="numeric" maxLength={5} aria-label="Time" value={typed ?? value}
        onChange={event => type(event.target.value)} onBlur={() => setTyped(null)}
        onKeyDown={event => {
          if (event.key !== 'Enter') return;
          event.preventDefault(); // Not the form around it.
          setTyped(null);
        }} />
      <div ref={columns}>
        <div role="group" aria-label="Hour">
          {HOURS.map(item => <button key={item} type="button" aria-pressed={item === hour} onClick={() => onChange(`${pad(item)}:${pad(minute)}`)}>{pad(item)}</button>)}
        </div>
        <div role="group" aria-label="Minute">
          {MINUTES.map(item => <button key={item} type="button" aria-pressed={item === minute} onClick={() => onChange(`${pad(hour)}:${pad(item)}`)}>{pad(item)}</button>)}
        </div>
      </div>
    </div>
  );
}
