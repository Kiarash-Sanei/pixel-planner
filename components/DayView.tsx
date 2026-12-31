'use client';

import { useToday } from '@/lib/today';
import DayPanel from './DayPanel';
import Planner from './Planner';

export default function DayView({ date }: { date: string }) {
  const today = useToday();
  return today && (
    <div className="workbench">
      <DayPanel key={date} date={date} today={today} />
      <Planner key={`plan-${date}`} date={date} isToday={date === today} />
    </div>
  );
}
