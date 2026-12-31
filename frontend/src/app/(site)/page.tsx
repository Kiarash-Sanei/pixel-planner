import type { Metadata } from 'next';
import CalendarPage from '@/features/calendar/CalendarPage';

export const metadata: Metadata = { alternates: { canonical: '/' } };

export default function Page() {
  return <CalendarPage />;
}
