import { api } from './api';

type Link = { path: string | null };

export const fetchCalendarLink = async () => (await api<Link>('GET', 'calendar/')).path;
export const removeCalendarLink = () => api('DELETE', 'calendar/');
/** Events have no time zone, so the calendar is told to use this device's. */
export const createCalendarLink = async () =>
  (await api<{ path: string }>('POST', 'calendar/', { zone: Intl.DateTimeFormat().resolvedOptions().timeZone })).path;

/** Google's "add this calendar" screen for the link. */
export const googleAddUrl = (path: string) =>
  `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(`webcal://${location.host}${path}`)}`;
