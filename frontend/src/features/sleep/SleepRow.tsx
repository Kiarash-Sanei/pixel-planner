'use client';

import { useState, type FormEvent } from 'react';
import { inHours } from '@/features/planner/events';
import { useRequest } from '@/shared/hooks/useRequest';
import FormError from '@/shared/ui/FormError';
import { correctSleep, resetSleep, type Night } from './sleep';

type Props = { date: string; night: Night | null; onChange: () => void };

/** Hours of sleep before the day, which can be corrected by hand. */
export default function SleepRow({ date, night, onChange }: Props) {
  const [form, setForm] = useState<{ hours: string; minutes: string } | null>(null);
  const { busy, error, setError, run } = useRequest();
  const calculated = night?.calculated;

  const open = () => {
    const minutes = night?.minutes ?? 8 * 60;
    setForm({ hours: String(Math.floor(minutes / 60)), minutes: String(minutes % 60) });
  };
  const finish = (work: () => Promise<unknown>) => run(async () => {
    await work();
    setForm(null);
    onChange();
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (form) finish(() => correctSleep(date, Number(form.hours) * 60 + Number(form.minutes)));
  };

  if (!form) {
    return (
      <div className="hours-row sleep-row">
        <span className="hours-sleep">
          <strong>Sleep</strong> {night ? `${inHours(night.minutes)}h` : 'unknown'}
          {night?.corrected ? ' · corrected by hand'
            : calculated && ` · ${calculated.from.slice(11)}–${calculated.to.slice(11)}, between your events`}
        </span>
        <button type="button" className="mini-link" onClick={open}>{night ? 'Correct sleep' : 'Add sleep'}</button>
      </div>
    );
  }
  return (
    <form className="form sleep-form" onSubmit={submit}>
      <div className="sleep-fields">
        <label>Hours slept
          <input type="number" inputMode="numeric" required autoFocus min={0} max={24} value={form.hours}
            onChange={e => setForm({ ...form, hours: e.target.value })} />
        </label>
        <label>Minutes
          <input type="number" inputMode="numeric" required min={0} max={59} value={form.minutes}
            onChange={e => setForm({ ...form, minutes: e.target.value })} />
        </label>
      </div>
      <FormError>{error}</FormError>
      <div className="dialog-btn-row">
        <button type="submit" className="btn-soft-sm" disabled={busy}>Save sleep</button>
        {night?.corrected && (
          <button type="button" className="btn-soft-sm" disabled={busy} onClick={() => finish(() => resetSleep(date))}>Calculate from events</button>
        )}
        <button type="button" className="btn-soft-sm" onClick={() => { setForm(null); setError(''); }}>Cancel</button>
      </div>
    </form>
  );
}
