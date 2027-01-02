'use client';

import { useState } from 'react';
import { weekdayOf } from '@/features/planner/events';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useLive } from '@/shared/hooks/useLive';
import { useToday } from '@/shared/hooks/useToday';
import { errorText } from '@/shared/lib/api';
import { shiftDay } from '@/shared/lib/dates';
import DoneButton from '@/shared/ui/DoneButton';
import { useNotices } from '@/shared/ui/Notices';
import HabitDialog from './HabitDialog';
import { daysText, fetchHabits, markHabit, type Habit } from './habits';

const WEEKS = 53;

/** Every habit with its streak and a year of pixels. */
export default function HabitsPage() {
  const today = useToday();
  const { notify } = useNotices();
  const { data: habits, failure, load } = useLive(fetchHabits);
  const [editor, setEditor] = useState<{ habit: Habit | null } | null>(null);
  const [busy, setBusy] = useState(false);

  const toggle = async (habit: Habit, date: string) => {
    setBusy(true);
    try {
      await markHabit(habit.id, date, !habit.days.includes(date));
    } catch (error) {
      notify(errorText(error), 6000);
    }
    await load();
    setBusy(false);
  };

  return today && (
    <section className="panel" aria-labelledby="habits-heading">
      <div className="chart-head">
        <h1 id="habits-heading" className="plan-title">Habits</h1>
        <button type="button" className="btn-soft" onClick={() => setEditor({ habit: null })}>+ New habit</button>
      </div>
      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}
      {!habits && !failure && <p className="chart-hint" role="status">Loading…</p>}
      {habits?.length === 0 && <p className="chart-hint">No habits yet. Add something you want to do every day, then mark it here or on the day’s page.</p>}
      <ul className="habit-list">
        {habits?.map(habit => (
          <li key={habit.id} className="book-card">
            <div className="habit-head">
              <DoneButton name={`${habit.name} today`} done={habit.days.includes(today)} disabled={busy} onToggle={() => toggle(habit, today)} />
              <h2><bdi>{habit.name}</bdi></h2>
              <span className="task-note">{daysText(habit.streak)} in a row · best {habit.best} · {habit.days.length} in total</span>
              <button type="button" className="mini-link" onClick={() => setEditor({ habit })}>Edit habit</button>
            </div>
            <HabitYear habit={habit} today={today} />
          </li>
        ))}
      </ul>
      {habits && habits.length > 0 && <p className="chart-hint">The button marks today. For another day, open it in the calendar.</p>}
      {editor && (
        <HabitDialog habit={editor.habit} onClose={() => setEditor(null)} onDone={message => {
          setEditor(null);
          notify(message);
          load();
        }} />
      )}
    </section>
  );
}

/** The last year, a column for each week from Monday to Sunday. */
function HabitYear({ habit, today }: { habit: Habit; today: string }) {
  const calendar = useCalendar();
  const done = new Set(habit.days);
  const first = shiftDay(today, -weekdayOf(today) - (WEEKS - 1) * 7);
  const days = Array.from({ length: WEEKS * 7 }, (_, index) => shiftDay(first, index)).filter(day => day <= today);
  return (
    <div className="habit-year" role="img" aria-label={`Done on ${daysText(days.filter(day => done.has(day)).length)} of the last year`}>
      {days.map(day => <span key={day} title={calendar.full(day)} className={done.has(day) ? 'on' : undefined} />)}
    </div>
  );
}
