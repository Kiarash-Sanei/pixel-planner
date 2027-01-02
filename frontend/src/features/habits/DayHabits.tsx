'use client';

import { useState } from 'react';
import { useLive } from '@/shared/hooks/useLive';
import { errorText } from '@/shared/lib/api';
import { useNotices } from '@/shared/ui/Notices';
import { fetchHabits, markHabit, type Habit } from './habits';

/** The habits of one day, each marked with a tap. Nothing until there are habits. */
export default function DayHabits({ date }: { date: string }) {
  const { notify } = useNotices();
  const { data: habits, load } = useLive(fetchHabits);
  const [busy, setBusy] = useState(false);
  if (!habits?.length) return null;
  const done = habits.filter(habit => habit.days.includes(date)).length;

  const toggle = async (habit: Habit) => {
    setBusy(true);
    try {
      await markHabit(habit.id, date, !habit.days.includes(date));
    } catch (error) {
      notify(errorText(error), 6000);
    }
    await load();
    setBusy(false);
  };

  return (
    <div className="field-block">
      <div className="field-head">
        <span className="field-label">Habits</span>
        <span className="field-meta">{done}/{habits.length}</span>
      </div>
      <div className="chip-row" role="group" aria-label="Habits">
        {habits.map(habit => (
          <button key={habit.id} type="button" className="tag-chip" aria-pressed={habit.days.includes(date)} disabled={busy}
            onClick={() => toggle(habit)}><bdi>{habit.name}</bdi></button>
        ))}
      </div>
    </div>
  );
}
