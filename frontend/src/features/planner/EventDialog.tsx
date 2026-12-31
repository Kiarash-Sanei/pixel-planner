'use client';

import { useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import Dropdown from '@/shared/ui/Dropdown';
import FormError from '@/shared/ui/FormError';
import { KINDS, REPEATS, addMinutes, createEvent, deleteEvent, minutesBetween, updateEvent,
  type EventInput, type Kind, type PlanEvent, type Scope } from './events';

type Props = {
  /** The event being edited, or null for a new one. */
  event: PlanEvent | null;
  initial: EventInput;
  /** Whether the day is marked as a date. */
  onDate: boolean;
  onClose: () => void;
  onDone: (message: string) => void;
};

export default function EventDialog({ event, initial, onDate, onClose, onDone }: Props) {
  const [form, setForm] = useState(initial);
  const [scope, setScope] = useState<Scope>('this');
  const { busy, error, run } = useRequest();
  const series = Boolean(event?.repeat);
  const onlyThis = series && scope === 'this';

  const set = (change: Partial<EventInput>) => setForm(current => ({ ...current, ...change }));
  // Moving the start keeps the length.
  const setStart = (starts_at: string) =>
    set({ starts_at, ends_at: addMinutes(starts_at, minutesBetween(form.starts_at, form.ends_at)) });

  const startDate = form.starts_at.slice(0, 10);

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
          <label>Starts
            <input type="datetime-local" required value={form.starts_at} onChange={e => e.target.value && setStart(e.target.value.slice(0, 16))} />
          </label>
          <label>Ends
            <input type="datetime-local" required min={form.starts_at} value={form.ends_at}
              onChange={e => e.target.value && set({ ends_at: e.target.value.slice(0, 16) })} />
          </label>
        </div>

        {!onlyThis && (
          <div className="form-row">
            <Dropdown label="Repeat" value={form.repeat} options={REPEATS} onChange={repeat => set({ repeat })} />
            {form.repeat && (
              <label>Until (optional)
                <input type="date" min={startDate} value={form.repeat_until ?? ''} onChange={e => set({ repeat_until: e.target.value || null })} />
              </label>
            )}
          </div>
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
