'use client';

import { useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import FormError from '@/shared/ui/FormError';
import { Heart } from '@/shared/ui/icons';
import { deleteDatePlan, saveDatePlan, type DatePlan } from './date-plans';
import type { PlanEvent } from './events';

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
  const { busy, error, setError, run } = useRequest();

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (form) run(async () => {
      onChange(await saveDatePlan(date, form));
      setForm(null);
    });
  };

  const remove = () => run(async () => {
    await deleteDatePlan(date);
    onChange(null);
  });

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
        <FormError>{error}</FormError>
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
                {event.starts_at.slice(11)} · <bdi>{event.title || '(No title)'}</bdi>{event.done && ' ✓'}
              </button>
            </li>
          ))}
        </ul>
      )}
      <FormError>{error}</FormError>
      <div className="dialog-btn-row">
        <button type="button" className="btn-soft-sm" onClick={onAddEvent}>+ Add to the date</button>
        <button type="button" className="btn-soft-sm" onClick={() => setForm(plan)}>Edit date</button>
        <ConfirmButton className="btn-soft-sm" label="Remove date" confirmLabel="Tap again to remove" disabled={busy} onConfirm={remove} />
      </div>
    </div>
  );
}
