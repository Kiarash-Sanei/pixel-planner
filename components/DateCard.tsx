'use client';

import { useState, type FormEvent } from 'react';
import { errorText } from '@/lib/api';
import { deleteDatePlan, saveDatePlan, type DatePlan } from '@/lib/date-plans';
import type { PlanEvent } from '@/lib/events';
import { Heart } from './icons';

type Props = {
  date: string;
  plan: DatePlan | null;
  events: PlanEvent[];
  onChange: (plan: DatePlan | null) => void;
  onAddEvent: () => void;
  onOpenEvent: (event: PlanEvent) => void;
};

/** Marks the day as a date: who with, what about, and which events belong to it. */
export default function DateCard({ date, plan, events, onChange, onAddEvent, onOpenEvent }: Props) {
  const [form, setForm] = useState<DatePlan | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(errorText(reason));
    }
    setBusy(false);
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (form) run(async () => {
      onChange(await saveDatePlan(date, form));
      setForm(null);
    });
  };

  const remove = () => {
    if (!confirming) return setConfirming(true);
    run(async () => {
      await deleteDatePlan(date);
      setConfirming(false);
      onChange(null);
    });
  };

  if (form) {
    return (
      <form className="date-card form" onSubmit={submit}>
        <label>Date with
          <input type="text" dir="auto" maxLength={100} required autoFocus value={form.person}
            onChange={e => setForm({ ...form, person: e.target.value })} />
        </label>
        <label>About this date
          <textarea dir="auto" rows={3} maxLength={4000} value={form.description}
            onChange={e => setForm({ ...form, description: e.target.value })} />
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="dialog-btn-row">
          <button type="submit" className="btn-soft" disabled={busy}>Save date</button>
          <button type="button" className="btn-soft" onClick={() => { setForm(null); setError(''); }}>Cancel</button>
        </div>
      </form>
    );
  }

  if (!plan) {
    return (
      <button type="button" className="btn-soft-sm date-start" onClick={() => setForm({ person: '', description: '' })}>
        <Heart /> Make this a date
      </button>
    );
  }

  return (
    <div className="date-card">
      <h3><Heart /> Date with <bdi>{plan.person}</bdi></h3>
      {plan.description && <p dir="auto" className="date-description">{plan.description}</p>}
      {events.length > 0 && (
        <ul>
          {events.map(event => (
            <li key={`${event.id}-${event.occurrence}`}>
              <button type="button" className="mini-link" onClick={() => onOpenEvent(event)}>
                {event.all_day ? 'All day' : event.starts_at.slice(11)} · <bdi>{event.title || '(No title)'}</bdi>{event.done && ' ✓'}
              </button>
            </li>
          ))}
        </ul>
      )}
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="dialog-btn-row">
        <button type="button" className="btn-soft-sm" onClick={onAddEvent}>+ Add to the date</button>
        <button type="button" className="btn-soft-sm" onClick={() => { setConfirming(false); setForm(plan); }}>Edit date</button>
        <button type="button" className="btn-soft-sm" disabled={busy} onClick={remove}>{confirming ? 'Tap again to remove' : 'Remove date'}</button>
      </div>
    </div>
  );
}
