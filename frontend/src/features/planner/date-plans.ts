import { api } from '@/shared/lib/api';

/** A day spent on a date with someone. */
export type DatePlan = { person: string; description: string };

export const fetchDatePlans = async (from: string, to: string) =>
  (await api<{ dates: Record<string, DatePlan> }>('GET', `dates/?from=${from}&to=${to}`)).dates;
export const saveDatePlan = (date: string, plan: DatePlan) => api<DatePlan>('PUT', `dates/${date}/`, plan);
export const deleteDatePlan = (date: string) => api('DELETE', `dates/${date}/`);
