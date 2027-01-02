import type { Hours } from '@/features/planner/events';
import { api } from '@/shared/lib/api';

/** Hours here are hours, not minutes. */
export type Week = {
  moods_logged: number;
  average_mood: number | null;
  top_tag: string | null;
  hours_done: Hours;
  hours_planned: number;
  average_sleep_hours: number | null;
  nights_with_sleep: number;
  tasks_done: string[];
  pages_read: number;
  habits: { name: string; days: number }[];
};
export type Review = { from: string; to: string; this_week: Week; week_before: Week; reflection: string };

/** A comparison over the last year. `ready` needs enough days in each group, `clear` means they really differ. */
export type Pattern = {
  key: string;
  title: string;
  unit: 'mood' | 'percent';
  ready: boolean;
  clear: boolean;
  groups: { name: string; count: number; value: number | null; days: string[] }[];
};

export const fetchReview = (date: string) => api<Review>('GET', `reviews/${date}/`);
export const saveReflection = async (date: string, text: string, base: string) =>
  (await api<{ text: string }>('PUT', `reviews/${date}/`, { text, base })).text;
export const fetchPatterns = async () => (await api<{ patterns: Pattern[] }>('GET', 'patterns/')).patterns;
