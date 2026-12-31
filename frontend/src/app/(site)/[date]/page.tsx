import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import DayPage from '@/features/day/DayPage';
import { formatLong, isDateKey, toDate } from '@/shared/lib/dates';

type Props = { params: Promise<{ date: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { date } = await params;
  return isDateKey(date) ? { title: formatLong(toDate(date)), robots: { index: false } } : {};
}

export default async function Page({ params }: Props) {
  const { date } = await params;
  if (!isDateKey(date)) notFound();
  return <DayPage date={date} />;
}
