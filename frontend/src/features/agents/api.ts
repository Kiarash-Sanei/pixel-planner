import { api } from '@/shared/lib/api';

/** Name of a permission and what it allows. */
export type Permissions = Record<string, string>;

export type Request = { name: string; verified_site: string | null; returns_to: string; permissions: Permissions };

// The query is what the agent put in the address of the approval page.
export const fetchRequest = (query: string) => api<Request>('GET', `oauth/approval/${query}`);
export const answerRequest = async (query: string, answer: { allow: boolean; permissions?: string[] }) =>
  (await api<{ redirect: string }>('POST', `oauth/approval/${query}`, answer)).redirect;

export type Agent = {
  id: number;
  name: string;
  permissions: string[];
  connected_at: string;
  last_used_at: string | null;
  /** Only for tokens. */
  expires_at: string | null;
};
export type Action = { agent: string; tool: string; target: string; at: string };
export type Overview = { permissions: Permissions; agents: Agent[]; actions: Action[] };

export const fetchAgents = () => api<Overview>('GET', 'agents/');
export const createToken = (token: { name: string; permissions: string[]; days: number }) =>
  api<Overview & { token: string }>('POST', 'agents/', token);
export const disconnectAgent = (id: number) => api('DELETE', `agents/${id}/`);
