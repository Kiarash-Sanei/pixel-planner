import { api } from '@/shared/lib/api';

/** The sleep before a day. `calculated` is the gap between the events around the night, or null if they don't say. */
export type Night = {
  minutes: number;
  corrected: boolean;
  calculated: { minutes: number; from: string; to: string } | null;
};

/** By the day of waking up. Unknown nights are left out. */
export const fetchSleep = async (from: string, to: string) =>
  (await api<{ sleep: Record<string, Night> }>('GET', `sleep/?from=${from}&to=${to}`)).sleep;
export const correctSleep = (date: string, minutes: number) => api<Night>('PUT', `sleep/${date}/`, { minutes });
export const resetSleep = (date: string) => api('DELETE', `sleep/${date}/`);
