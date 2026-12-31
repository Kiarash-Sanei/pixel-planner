'use client';

import { useToday } from '@/lib/today';
import DayPanel from './DayPanel';
import Diary from './Diary';
import Planner from './Planner';

export default function DayView({ date }: { date: string }) {
  const today = useToday();
  return today && (
    <div className="workbench">
      <div className="day-column">
        <DayPanel key={date} date={date} today={today} />
        <Diary key={`diary-${date}`} date={date} />
      </div>
      <Planner key={`plan-${date}`} date={date} isToday={date === today} />
    </div>
  );
}
