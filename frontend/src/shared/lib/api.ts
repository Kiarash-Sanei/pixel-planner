import type { Entries, Entry } from '@/features/moods/entries';

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

/** Fired when the server says the login has expired. */
export const LOGGED_OUT = 'mood-pixels:logged-out';

type Method = 'GET' | 'POST' | 'PUT' | 'DELETE';

export async function api<T = void>(method: Method, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (method !== 'GET') headers['X-CSRFToken'] = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? '';

  let response: Response;
  try {
    response = await fetch(`/api/${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError('Could not reach the server. Check your connection.', 0);
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (response.ok) return data as T;
  if (response.status === 401 && path !== 'login/') window.dispatchEvent(new Event(LOGGED_OUT));
  throw new ApiError(data?.error ?? 'Something went wrong on the server. Try again.', response.status);
}

export const errorText = (error: unknown) => (error instanceof Error ? error.message : 'Something went wrong.');

type Days = { days: Entries };
export const fetchDays = async () => (await api<Days>('GET', 'days/')).days;
export const mergeDays = async (days: Entries) => (await api<Days>('POST', 'days/', { days })).days;
export const replaceDays = async (days: Entries) => (await api<Days>('PUT', 'days/', { days })).days;
export const putDay = (date: string, entry: Entry | null, base?: Entry) => entry
  ? api('PUT', `days/${date}/`, { entry, base: base ?? null })
  : api('DELETE', `days/${date}/`, { base: base ?? null });
