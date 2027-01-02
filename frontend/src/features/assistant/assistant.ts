import { api, type Acted } from '@/shared/lib/api';

/** Fired by the profile menu to show or hide the character. */
export const SWITCH = 'pixel:switch-assistant';

export type Face = 'happy' | 'proud' | 'calm' | 'sad' | 'surprised' | 'sleepy';
export type Comment = { text: string; face: Face };
export type Message = {
  key: string;
  kind: string;
  text: string;
  evidence: { label: string; value: string }[];
  action: { label: string; href: string } | null;
};
export type AssistantState = { on: boolean; quiet: string[]; kinds: Record<string, string>; messages: Message[] };

export const fetchAssistant = () => api<AssistantState>('GET', 'assistant/');
export const changeAssistant = (change: { on?: boolean; quiet?: string[] }) => api<AssistantState>('PUT', 'assistant/', change);
export const dismissMessage = (key: string) => api<AssistantState>('POST', 'assistant/dismiss/', { key });

type Did = { action: string; id?: number; date?: string };

/** What a request to the server did, in the words the server comments on. Null for things that need no comment. */
export function whatHappened({ method, path, body, result }: Acted): Did | null {
  const [address, query] = path.split('?');
  const [part, first, second, third] = address.split('/');
  const sent = (body ?? {}) as { done?: boolean; starts_at?: string };
  const made = (result ?? {}) as { id?: number; starts_at?: string };
  const verb = method === 'POST' ? 'added' : method === 'DELETE' ? 'removed' : 'changed';
  const id = Number(first) || made.id;
  const done = sent.done ? 'done' : 'undone';

  switch (part) {
    case 'events': {
      const occurrence = new URLSearchParams(query).get('occurrence') ?? undefined;
      if (second === 'done') return { action: `event_${done}`, id, date: occurrence };
      return { action: `event_${verb}`, id, date: (verb === 'removed' ? occurrence : sent.starts_at)?.slice(0, 10) };
    }
    case 'tasks': return { action: second === 'done' ? `task_${done}` : `task_${verb}`, id };
    case 'habits': return second === 'days' ? { action: `habit_${done}`, id, date: third } : { action: `habit_${verb}`, id };
    case 'books':
      if (second === 'days') return { action: method === 'DELETE' ? 'reading_removed' : 'reading_saved', id, date: third };
      return { action: `book_${verb}`, id };
    case 'days':
      if (!first) return { action: 'moods_cleared' };
      return { action: method === 'DELETE' ? 'mood_removed' : 'mood_logged', date: first };
    case 'sleep': return { action: 'sleep_changed', date: first };
    case 'diary': return { action: 'diary_saved', date: first };
    case 'dates': return { action: method === 'DELETE' ? 'date_removed' : 'date_saved', date: first };
    case 'reviews': return { action: 'reflection_saved', date: first };
    case 'profile': return first === 'zone' ? null : { action: 'profile_changed' };
    case 'calendar': return { action: 'calendar_changed' };
    case 'agents': return { action: 'agents_changed' };
    case 'everything': return { action: 'restored' };
    default: return null;
  }
}

export function fetchComment({ action, id, date }: Did) {
  const query = new URLSearchParams({ action });
  if (id) query.set('id', String(id));
  if (date) query.set('date', date);
  return api<Comment>('GET', `assistant/comment/?${query}`);
}
