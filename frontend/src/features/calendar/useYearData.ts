import { useEffect, useState } from 'react';
import { fetchDatePlans, type DatePlan } from '@/features/planner/date-plans';
import { fetchHours, type Hours } from '@/features/planner/events';
import { fetchSleep, type Night } from '@/features/sleep/sleep';
import { errorText } from '@/shared/lib/api';
import { useNotices } from '@/shared/ui/Notices';

/** Done hours, sleep and dates from `first` until `end`, by day. Empty while loading. */
export function useYearData(first: string, end: string) {
  const { notify } = useNotices();
  const [hours, setHours] = useState<Record<string, Hours>>({});
  const [sleep, setSleep] = useState<Record<string, Night>>({});
  const [dates, setDates] = useState<Record<string, DatePlan>>({});
  useEffect(() => {
    let current = true;
    setHours({});
    setSleep({});
    setDates({});
    // Wait a moment, so clicking through years doesn't fetch each one.
    const timer = setTimeout(() => {
      const range = [first, end] as const;
      Promise.all([fetchHours(...range), fetchDatePlans(...range), fetchSleep(...range)])
        .then(([foundHours, foundDates, foundSleep]) => {
          if (!current) return;
          setHours(foundHours);
          setDates(foundDates);
          setSleep(foundSleep);
        })
        .catch(error => current && notify(errorText(error), 6000));
    }, 150);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [first, end, notify]);
  return { hours, sleep, dates };
}
