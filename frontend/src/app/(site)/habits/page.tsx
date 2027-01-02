import type { Metadata } from 'next';
import HabitsPage from '@/features/habits/HabitsPage';

export const metadata: Metadata = { title: 'Habits', robots: { index: false } };

export default function Page() {
  return <HabitsPage />;
}
