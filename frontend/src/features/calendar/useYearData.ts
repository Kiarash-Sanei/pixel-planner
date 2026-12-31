import { useEffect, useState } from 'react';
import { fetchDatePlans, type DatePlan } from '@/features/planner/date-plans';
import { fetchHours, type Hours } from '@/features/planner/events';
import { errorText } from '@/shared/lib/api';
import { useNotices } from '@/shared/ui/Notices';

/** Done hours and dates for a year, by day. Empty while loading. */
export function useYearData(year: number) {
  const { notify } = useNotices();
  const [hours, setHours] = useState<Record<string, Hours>>({});
  const [dates, setDates] = useState<Record<string, DatePlan>>({});
  useEffect(() => {
    let current = true;
    setHours({});
    setDates({});
    // Wait a moment, so clicking through years doesn't fetch each one.
    const timer = setTimeout(() => {
      const range = [`${year}-01-01`, `${year + 1}-01-01`] as const;
      Promise.all([fetchHours(...range), fetchDatePlans(...range)])
        .then(([foundHours, foundDates]) => {
          if (!current) return;
          setHours(foundHours);
          setDates(foundDates);
        })
        .catch(error => current && notify(errorText(error), 6000));
    }, 150);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [year, notify]);
  return { hours, dates };
}
