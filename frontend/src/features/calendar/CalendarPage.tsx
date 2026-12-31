'use client';

import { useToday } from '@/shared/hooks/useToday';
import CalendarPanel from './CalendarPanel';

/** The calendar. Moods are only set on a day's own page. */
export default function CalendarPage() {
  const today = useToday();
  return today && <CalendarPanel today={today} />;
}
