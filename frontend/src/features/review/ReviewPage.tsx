'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { useCallback, useState, type FormEvent } from 'react';
import { weekdayOf } from '@/features/planner/events';
import { tagLabel } from '@/features/moods/moods';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useLive } from '@/shared/hooks/useLive';
import { useRequest } from '@/shared/hooks/useRequest';
import { useToday } from '@/shared/hooks/useToday';
import { isDateKey, shiftDay } from '@/shared/lib/dates';
import FormError from '@/shared/ui/FormError';
import { ChevronLeft, ChevronRight } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import Patterns from './Patterns';
import { fetchReview, saveReflection, type Review } from './review';

const mondayOf = (date: string) => shiftDay(date, -weekdayOf(date));

/** A week in numbers with room to write about it, then the patterns of the last year. */
export default function ReviewPage() {
  const today = useToday();
  const asked = useSearchParams().get('week') ?? '';
  if (!today) return null;
  const week = mondayOf(isDateKey(asked) && asked <= today ? asked : today);
  return (
    <div className="review">
      <WeekReview key={week} week={week} current={week === mondayOf(today)} />
      <Patterns />
    </div>
  );
}

function WeekReview({ week, current }: { week: string; current: boolean }) {
  const router = useRouter();
  const calendar = useCalendar();
  const { data, failure, load } = useLive(useCallback(() => fetchReview(week), [week]));
  const last = shiftDay(week, 6);
  const go = (date: string) => router.push(`/review/?week=${date}`);

  return (
    <section className="panel" aria-labelledby="review-heading">
      <div className="date-nav">
        <button type="button" className="icon-btn" aria-label="Previous week" onClick={() => go(shiftDay(week, -7))}><ChevronLeft /></button>
        <div className="date-center">
          <h1 id="review-heading" className="date-title">{calendar.day(week)} – {calendar.full(last)}</h1>
          <p className="date-jalali">{calendar.other(week)} – {calendar.other(last)}</p>
          <div className="date-sub-row">
            {current ? <span>This week, so far</span> : <button type="button" className="mini-link" onClick={() => router.push('/review/')}>This week</button>}
          </div>
        </div>
        <button type="button" className="icon-btn" aria-label="Next week" disabled={current} onClick={() => go(shiftDay(week, 7))}><ChevronRight /></button>
      </div>
      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}
      {!data ? !failure && <p className="chart-hint" role="status">Loading…</p> : (
        <>
          <Numbers review={data} />
          <Reflection week={week} saved={data.reflection} onSaved={load} />
        </>
      )}
    </section>
  );
}

function Numbers({ review: { this_week: now, week_before: before } }: { review: Review }) {
  const tiles: [label: string, value: string | number | null, before: string | number | null][] = [
    ['Average mood', now.average_mood, before.average_mood],
    ['Moods logged', `${now.moods_logged}/7`, `${before.moods_logged}/7`],
    ['Sleep a night', now.average_sleep_hours && `${now.average_sleep_hours}h`, before.average_sleep_hours && `${before.average_sleep_hours}h`],
    ['Serious done', `${now.hours_done.serious}h`, `${before.hours_done.serious}h`],
    ['Fun done', `${now.hours_done.fun}h`, `${before.hours_done.fun}h`],
    ['Hours planned', `${now.hours_planned}h`, `${before.hours_planned}h`],
    ['Tasks finished', now.tasks_done.length, before.tasks_done.length],
    ['Pages read', now.pages_read, before.pages_read],
    ['Top tag', now.top_tag && tagLabel(now.top_tag), before.top_tag && tagLabel(before.top_tag)],
  ];
  return (
    <>
      <div className="stats-strip review-tiles">
        {tiles.map(([label, value, earlier]) => (
          <div key={label} className="stat-box">
            <span className={label === 'Top tag' ? 'stat-num stat-top' : 'stat-num'}>{value ?? '—'}</span>
            <span className="stat-label">{label}</span>
            <span className="stat-label">Week before: {earlier ?? '—'}</span>
          </div>
        ))}
      </div>
      {now.tasks_done.length > 0 && (
        <div className="field-block">
          <h2 className="review-title">Finished tasks</h2>
          <ul className="review-tasks">{now.tasks_done.map((name, index) => <li key={index}><bdi>{name}</bdi></li>)}</ul>
        </div>
      )}
      {now.habits.length > 0 && (
        <div className="field-block">
          <h2 className="review-title">Habits</h2>
          <ul className="review-habits">
            {now.habits.map((habit, index) => (
              <li key={index}>
                <bdi>{habit.name}</bdi>
                <span className="habit-week" aria-hidden="true">{Array.from({ length: 7 }, (_, day) => <i key={day} className={day < habit.days ? 'on' : undefined} />)}</span>
                <span className="task-note">{habit.days} of 7 days</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

function Reflection({ week, saved, onSaved }: { week: string; saved: string; onSaved: () => Promise<void> }) {
  // Unsaved text, with the saved text it started from.
  const [edit, setEdit] = useState<{ text: string; base: string } | null>(null);
  const { notify } = useNotices();
  const { busy, error, run } = useRequest();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!edit) return;
    run(async () => {
      await saveReflection(week, edit.text, edit.base);
      await onSaved();
      setEdit(null);
      notify('Saved');
    });
  };

  return (
    <form className="form field-block" onSubmit={submit}>
      <label>Your thoughts on this week
        <textarea dir="auto" rows={4} maxLength={4000} placeholder="What went well? What would you change?" value={edit?.text ?? saved}
          onChange={e => setEdit({ text: e.target.value, base: edit?.base ?? saved })} />
      </label>
      <FormError>{error}</FormError>
      <button type="submit" className="btn-soft" disabled={busy || !edit}>Save thoughts</button>
    </form>
  );
}
