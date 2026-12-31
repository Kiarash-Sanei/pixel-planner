import { useCallback, useEffect, useRef, useState } from 'react';
import { errorText } from '@/shared/lib/api';
import { shiftDay } from '@/shared/lib/dates';
import { useNotices } from '@/shared/ui/Notices';
import { fetchDatePlans, type DatePlan } from './date-plans';
import { fetchEvents, markDone, updateEvent, type PlanEvent } from './events';

/** One day's events and date, kept up to date. Quick changes show at once, then save. */
export function useDayPlan(date: string) {
  const { notify } = useNotices();
  const [events, setEvents] = useState<PlanEvent[] | null>(null);
  const [datePlan, setDatePlan] = useState<DatePlan | null>(null);
  const [failure, setFailure] = useState('');
  const requests = useRef(0);

  const load = useCallback(async () => {
    const request = ++requests.current;
    try {
      const next = shiftDay(date, 1);
      const [found, dates] = await Promise.all([fetchEvents(date, next), fetchDatePlans(date, next)]);
      if (request !== requests.current) return; // A newer request has the latest answer.
      setEvents(found);
      setDatePlan(dates[date] ?? null);
      setFailure('');
    } catch (error) {
      if (request === requests.current) setFailure(errorText(error));
    }
  }, [date]);

  useEffect(() => {
    load();
    const refresh = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', refresh);
    return () => {
      requests.current++;
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [load]);

  const change = async (event: PlanEvent, shown: Partial<PlanEvent>, save: () => Promise<unknown>) => {
    setEvents(list => list && list.map(item => (item === event ? { ...item, ...shown } : item)));
    try {
      await save();
    } catch (error) {
      notify(errorText(error), 6000);
    }
    load();
  };

  return {
    events, datePlan, setDatePlan, failure, load,
    setTimes: (event: PlanEvent, times: Pick<PlanEvent, 'starts_at' | 'ends_at'>) =>
      change(event, times, () => updateEvent(event, { ...event, ...times }, 'all')),
    toggleDone: (event: PlanEvent) => change(event, { done: !event.done }, () => markDone(event, !event.done)),
  };
}
