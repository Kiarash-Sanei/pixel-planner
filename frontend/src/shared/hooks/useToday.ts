import { useSyncExternalStore } from 'react';
import { todayKey } from '@/shared/lib/dates';

function subscribe(listener: () => void) {
  const timer = setInterval(listener, 30_000);
  document.addEventListener('visibilitychange', listener);
  return () => {
    clearInterval(timer);
    document.removeEventListener('visibilitychange', listener);
  };
}

/** Today's key, updated past midnight. Null on the server, which doesn't know the visitor's date. */
export const useToday = () => useSyncExternalStore<string | null>(subscribe, todayKey, () => null);
