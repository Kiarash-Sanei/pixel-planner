'use client';

import { useToday } from '@/lib/today';
import ChartPanel from './ChartPanel';
import DayPanel from './DayPanel';

export default function Home() {
  const today = useToday();
  return today && (
    <div className="workbench">
      <DayPanel key={today} date={today} today={today} planLink />
      <ChartPanel today={today} />
    </div>
  );
}
