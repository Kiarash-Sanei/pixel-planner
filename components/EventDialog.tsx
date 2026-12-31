'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { errorText } from '@/lib/api';
import { KINDS, REPEATS, addMinutes, createEvent, deleteEvent, minutesBetween, updateEvent,
  type EventInput, type Kind, type PlanEvent, type Scope } from '@/lib/events';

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
  const dialog = useRef<HTMLDialogElement>(null);
  const [form, setForm] = useState(initial);
  const [scope, setScope] = useState<Scope>('this');
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const series = Boolean(event?.repeat);
  const onlyThis = series && scope === 'this';

  useEffect(() => { dialog.current?.showModal(); }, []);

  const set = (change: Partial<EventInput>) => setForm(current => ({ ...current, ...change }));
  // Moving the start keeps the length.
  const setStart = (starts_at: string) =>
    set({ starts_at, ends_at: addMinutes(starts_at, minutesBetween(form.starts_at, form.ends_at)) });

  const startDate = form.starts_at.slice(0, 10);

  const run = async (work: () => Promise<unknown>, message: string) => {
    setBusy(true);
    setError('');
    try {
      await work();
      onDone(message);
    } catch (reason) {
      setError(errorText(reason));
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const input = { ...form, title: form.title.trim(), repeat_until: form.repeat ? form.repeat_until : null };
    run(() => (event ? updateEvent(event, input, scope) : createEvent(input)), event ? 'Event updated' : 'Event added');
  };

  const remove = () => {
    if (!confirming) return setConfirming(true);
    if (event) run(() => deleteEvent(event, scope), 'Event deleted');
  };

  return (
    <dialog ref={dialog} aria-labelledby="event-heading" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <div className="dialog-head">
          <h2 id="event-heading">{event ? 'Edit event' : 'New event'}</h2>
          <button type="button" aria-label="Close" onClick={() => dialog.current?.close()}>×</button>
        </div>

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
            <label>Repeat
              <select value={form.repeat} onChange={e => set({ repeat: e.target.value as EventInput['repeat'] })}>
                {Object.entries(REPEATS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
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

        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="logger-footer">
          <button type="submit" className="btn-primary" disabled={busy}>Save</button>
          {event && (
            <button type="button" className="btn-danger-ghost" disabled={busy} onClick={remove}>
              {!confirming ? 'Delete' : series && scope === 'all' ? 'Delete the whole series?' : 'Tap again to delete'}
            </button>
          )}
        </div>
      </form>
    </dialog>
  );
}
