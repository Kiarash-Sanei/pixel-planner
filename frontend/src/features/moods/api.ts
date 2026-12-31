import { api } from '@/shared/lib/api';
import type { Entries, Entry } from './entries';

type Days = { days: Entries };
export const fetchDays = async () => (await api<Days>('GET', 'days/')).days;
export const mergeDays = async (days: Entries) => (await api<Days>('POST', 'days/', { days })).days;
export const replaceDays = async (days: Entries) => (await api<Days>('PUT', 'days/', { days })).days;
export const putDay = (date: string, entry: Entry | null, base?: Entry) => entry
  ? api('PUT', `days/${date}/`, { entry, base: base ?? null })
  : api('DELETE', `days/${date}/`, { base: base ?? null });
