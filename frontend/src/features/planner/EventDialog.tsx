'use client';

import { useState, type FormEvent } from 'react';
import type { Task } from '@/features/tasks/tasks';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import DateField from '@/shared/ui/DateField';
import Dialog from '@/shared/ui/Dialog';
import Dropdown from '@/shared/ui/Dropdown';
import FormError from '@/shared/ui/FormError';
import { WEEKDAYS } from '@/shared/lib/dates';
import { KINDS, REPEATS, UNITS, addMinutes, createEvent, deleteEvent, minutesBetween, updateEvent, weekdayOf,
  type EventInput, type Kind, type PlanEvent, type Scope } from './events';

type Props = {
  /** The event being edited, or null for a new one. */
  event: PlanEvent | null;
  initial: EventInput;
  /** Whether the day is marked as a date. */
  onDate: boolean;
  tasks: Task[];
  onClose: () => void;
  onDone: (message: string) => void;
};

export default function EventDialog({ event, initial, onDate, tasks, onClose, onDone }: Props) {
  const [form, setForm] = useState(initial);
  const [scope, setScope] = useState<Scope>('this');
  const { busy, error, run } = useRequest();
  const series = Boolean(event?.repeat);
  const onlyThis = series && scope === 'this';

  const set = (change: Partial<EventInput>) => setForm(current => ({ ...current, ...change }));
  // Moving the start keeps the length.
  const setStart = (starts_at: string) => {
    const shift = weekdayOf(starts_at) - weekdayOf(form.starts_at);
    set({ starts_at, ends_at: addMinutes(starts_at, minutesBetween(form.starts_at, form.ends_at)),
      weekdays: form.weekdays.map(day => (day + shift + 7) % 7).sort() });
  };

  const startDate = form.starts_at.slice(0, 10);
  const startDay = weekdayOf(form.starts_at);
  const weekdays = form.weekdays.length ? form.weekdays : [startDay];
  const toggleDay = (day: number) =>
    set({ weekdays: (weekdays.includes(day) ? weekdays.filter(other => other !== day) : [...weekdays, day]).sort() });
  const choices: Record<string, string> = { none: 'None' };
  for (const task of tasks) if (!task.done || task.id === initial.task) choices[`task-${task.id}`] = task.name;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const input = { ...form, title: form.title.trim(), repeat_until: form.repeat ? form.repeat_until : null };
    run(async () => {
      await (event ? updateEvent(event, input, scope) : createEvent(input));
      onDone(event ? 'Event updated' : 'Event added');
    });
  };

  const remove = (target: PlanEvent) => run(async () => {
    await deleteEvent(target, scope);
    onDone('Event deleted');
  });

  return (
    <Dialog title={event ? 'Edit event' : 'New event'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>Title
          <input type="text" dir="auto" maxLength={200} value={form.title} autoFocus onChange={e => set({ title: e.target.value })} />
        </label>

        <div className="view-switch kind-switch" role="group" aria-label="Kind of event">
          {(Object.keys(KINDS) as Kind[]).map(kind => (
            <button key={kind} type="button" className={form.kind === kind ? 'seg-btn active' : 'seg-btn'}
              aria-pressed={form.kind === kind} onClick={() => set({ kind })}>{KINDS[kind]}</button>
          ))}
        </div>

        {(onDate || initial.part_of_date) && (
          <label className="check-row">
            <input type="checkbox" checked={form.part_of_date} onChange={e => set({ part_of_date: e.target.checked })} /> Part of the date
          </label>
        )}
        <div className="form-row">
          <DateField time label="Starts" value={form.starts_at} onChange={setStart} />
          <DateField time label="Ends" min={startDate} value={form.ends_at} onChange={ends_at => set({ ends_at })} />
        </div>

        {!onlyThis && (
          <div className="form-row">
            <Dropdown label="Repeat" value={form.repeat} options={REPEATS} onChange={repeat => set({ repeat })} />
            {form.repeat && (
              <label>Repeat every
                <span className="with-unit">
                  <input type="number" inputMode="numeric" required min={1} max={99} value={form.every || ''} onChange={e => set({ every: Number(e.target.value) })} />
                  {UNITS[form.repeat]}
                </span>
              </label>
            )}
            {form.repeat && (
              <DateField optional label="Until (optional)" min={startDate} value={form.repeat_until ?? ''} onChange={until => set({ repeat_until: until || null })} />
            )}
          </div>
        )}

        {!onlyThis && form.repeat === 'weekly' && (
          <fieldset>
            <legend>On these days</legend>
            <div className="weekday-row">
              {WEEKDAYS.map((day, index) => (
                <button key={day} type="button" className="tag-chip" aria-pressed={weekdays.includes(index)} disabled={index === startDay}
                  title={index === startDay ? 'The event starts on this day' : undefined} onClick={() => toggleDay(index)}>{day}</button>
              ))}
            </div>
          </fieldset>
        )}

        {Object.keys(choices).length > 1 && (
          <Dropdown label="For task (optional)" value={form.task && choices[`task-${form.task}`] ? `task-${form.task}` : 'none'} options={choices}
            onChange={choice => set({ task: choice === 'none' ? null : Number(choice.slice(5)) })} />
        )}

        <label>Location
          <input type="text" dir="auto" maxLength={200} value={form.location} onChange={e => set({ location: e.target.value })} />
        </label>
        <label>Description
          <textarea dir="auto" rows={3} maxLength={4000} value={form.description} onChange={e => set({ description: e.target.value })} />
        </label>

        {series && (
          <fieldset className="scope-row">
            <legend>Apply changes to</legend>
            <label className="check-row"><input type="radio" name="scope" checked={scope === 'this'} onChange={() => setScope('this')} /> This event only</label>
            <label className="check-row"><input type="radio" name="scope" checked={scope === 'all'} onChange={() => setScope('all')} /> All events in the series</label>
          </fieldset>
        )}

        <FormError>{error}</FormError>
        <div className="logger-footer">
          <button type="submit" className="btn-primary" disabled={busy}>Save</button>
          {event && (
            <ConfirmButton label="Delete" confirmLabel={series && scope === 'all' ? 'Delete the whole series?' : 'Tap again to delete'}
              disabled={busy} onConfirm={() => remove(event)} />
          )}
        </div>
      </form>
    </Dialog>
  );
}
