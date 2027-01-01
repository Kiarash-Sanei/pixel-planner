import { api } from '@/shared/lib/api';

export type TaskInput = {
  name: string;
  due: string | null;
  /** IDs of the tasks that must be done first. */
  waits_for: number[];
};
/** `waiting` means one of those is still open. */
export type Task = TaskInput & { id: number; done: boolean; waiting: boolean };

export const fetchTasks = async () => (await api<{ tasks: Task[] }>('GET', 'tasks/')).tasks;
export const createTask = (input: TaskInput) => api<Task>('POST', 'tasks/', input);
export const updateTask = (id: number, input: TaskInput) => api<Task>('PUT', `tasks/${id}/`, input);
export const deleteTask = (id: number) => api('DELETE', `tasks/${id}/`);
export const markTaskDone = (id: number, done: boolean) => api<Task>('PUT', `tasks/${id}/done/`, { done });
