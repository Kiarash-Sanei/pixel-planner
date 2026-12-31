'use client';

import { useToday } from '@/shared/hooks/useToday';
import ChartPanel from './CalendarPanel';

/** The calendar. Moods are only set on a day's own page. */
export default function Home() {
  const today = useToday();
  return today && <ChartPanel today={today} />;
}
