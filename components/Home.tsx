'use client';

import { useToday } from '@/lib/today';
import ChartPanel from './ChartPanel';

/** The calendar. Moods are only set on a day's own page. */
export default function Home() {
  const today = useToday();
  return today && <ChartPanel today={today} />;
}
