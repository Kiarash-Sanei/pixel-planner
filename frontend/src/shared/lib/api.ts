export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

/** Fired when the server says the login has expired. */
export const LOGGED_OUT = 'pixel:logged-out';

/** Fired after the server accepted a change, so the assistant can comment on it. */
export const ACTED = 'pixel:acted';
export type Acted = { method: Method; path: string; body: unknown; result: unknown };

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
  const data = response.status === 204 ? undefined : await response.json().catch(() => null);
  if (response.ok) {
    if (method !== 'GET') window.dispatchEvent(new CustomEvent<Acted>(ACTED, { detail: { method, path, body, result: data } }));
    return data as T;
  }
  if (response.status === 401 && path !== 'login/') window.dispatchEvent(new Event(LOGGED_OUT));
  throw new ApiError(data?.error ?? 'Something went wrong on the server. Try again.', response.status);
}

export const errorText = (error: unknown) => (error instanceof Error ? error.message : 'Something went wrong.');
