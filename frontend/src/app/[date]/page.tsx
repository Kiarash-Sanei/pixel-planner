import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import DayView from '@/features/day/DayPage';
import { formatLong, isDateKey, toDate } from '@/shared/lib/dates';

type Props = { params: Promise<{ date: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { date } = await params;
  return isDateKey(date) ? { title: `${formatLong(toDate(date))} · Mood Pixels` } : {};
}

export default async function Page({ params }: Props) {
  const { date } = await params;
  if (!isDateKey(date)) notFound();
  return <DayView date={date} />;
}
