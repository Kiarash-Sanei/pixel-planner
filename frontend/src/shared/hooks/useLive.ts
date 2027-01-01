import { useCallback, useEffect, useRef, useState } from 'react';
import { errorText } from '@/shared/lib/api';

/** Something from the server, read again when the tab comes back. Null while loading. Give it a `fetch` that stays the same. */
export function useLive<T>(fetch: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [failure, setFailure] = useState('');
  const requests = useRef(0);

  const load = useCallback(async () => {
    const request = ++requests.current;
    try {
      const found = await fetch();
      if (request !== requests.current) return; // A newer request has the latest answer.
      setData(found);
      setFailure('');
    } catch (error) {
      if (request === requests.current) setFailure(errorText(error));
    }
  }, [fetch]);

  useEffect(() => {
    load();
    const refresh = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', refresh);
    return () => {
      requests.current++;
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [load]);

  return { data, failure, load };
}
