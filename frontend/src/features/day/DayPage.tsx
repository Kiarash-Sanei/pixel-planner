'use client';

import Diary from '@/features/diary/Diary';
import Planner from '@/features/planner/Planner';
import { useToday } from '@/shared/hooks/useToday';
import DayPanel from './DayPanel';
import EarlierYears from './EarlierYears';

export default function DayPage({ date }: { date: string }) {
  const today = useToday();
  return today && (
    <div className="workbench">
      <div className="day-column">
        <DayPanel key={date} date={date} today={today} />
        <Diary key={`diary-${date}`} date={date} />
        <EarlierYears key={`years-${date}`} date={date} />
      </div>
      <Planner key={`plan-${date}`} date={date} isToday={date === today} isFuture={date > today} />
    </div>
  );
}
