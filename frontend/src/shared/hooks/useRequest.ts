import { useCallback, useState } from 'react';
import { errorText } from '@/shared/lib/api';

/** Runs one request at a time for a form, tracking whether it is busy and what went wrong. */
export function useRequest(startBusy = false) {
  const [busy, setBusy] = useState(startBusy);
  const [error, setError] = useState('');
  const run = useCallback(async (work: () => Promise<unknown>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(errorText(reason));
    }
    setBusy(false);
  }, []);
  return { busy, error, setError, run };
}
