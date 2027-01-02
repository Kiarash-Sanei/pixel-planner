import { api } from '@/shared/lib/api';

/** `days` holds every day it was done, oldest first. */
export type Habit = { id: number; name: string; streak: number; best: number; days: string[] };

export const fetchHabits = async () => (await api<{ habits: Habit[] }>('GET', 'habits/')).habits;
export const createHabit = (name: string) => api<Habit>('POST', 'habits/', { name });
export const renameHabit = (id: number, name: string) => api<Habit>('PUT', `habits/${id}/`, { name });
export const deleteHabit = (id: number) => api('DELETE', `habits/${id}/`);
export const markHabit = (id: number, date: string, done: boolean) => api<Habit>('PUT', `habits/${id}/days/${date}/`, { done });

export const daysText = (count: number) => `${count} ${count === 1 ? 'day' : 'days'}`;
