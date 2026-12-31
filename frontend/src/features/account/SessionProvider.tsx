'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { sameEntry, type Entries, type Entry } from '@/features/moods/entries';
import { LOGGED_OUT, api, errorText, fetchDays, mergeDays, putDay, replaceDays } from '@/shared/lib/api';
import type { Profile } from './profile';

type Session = {
  profile: Profile;
  setProfile: (profile: Profile) => void;
  entries: Entries;
  /** Shows at once, then saves. Rejects, and puts the old entry back, if the server refuses. */
  saveDay: (date: string, entry: Entry | null, base?: Entry) => Promise<void>;
  mergeAll: (entries: Entries) => Promise<void>;
  replaceAll: (entries: Entries) => Promise<void>;
  logOut: () => Promise<void>;
};

const Context = createContext<Session | null>(null);
export const useSession = () => useContext(Context)!;

type Status = { is: 'loading' } | { is: 'guest' } | { is: 'error'; message: string } | { is: 'ready'; profile: Profile };

export default function SessionProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>({ is: 'loading' });
  const [entries, setEntries] = useState<Entries>({});
  const shown = useRef<Entries>({}); // What the screen shows, including saves in flight.
  const stored = useRef<Entries>({}); // What the server last confirmed.
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const changes = useRef(0);

  const show = useCallback((next: Entries) => {
    shown.current = next;
    setEntries(next);
  }, []);
  const accept = useCallback((next: Entries) => {
    stored.current = next;
    show(next);
  }, [show]);

  const load = useCallback(async () => {
    try {
      const profile = await api<Profile | { username: null }>('GET', 'me/');
      if (profile.username === null) return setStatus({ is: 'guest' });
      accept(await fetchDays());
      setStatus({ is: 'ready', profile });
    } catch (error) {
      setStatus({ is: 'error', message: errorText(error) });
    }
  }, [accept]);

  useEffect(() => {
    load();
    const expired = () => setStatus({ is: 'guest' });
    window.addEventListener(LOGGED_OUT, expired);
    return () => window.removeEventListener(LOGGED_OUT, expired);
  }, [load]);

  // Pick up changes made on another device when the tab comes back.
  const ready = status.is === 'ready';
  useEffect(() => {
    if (!ready) return;
    const refresh = async () => {
      if (document.visibilityState !== 'visible') return;
      const before = changes.current;
      const latest = await fetchDays().catch(() => null);
      if (latest && before === changes.current) accept(latest);
    };
    document.addEventListener('visibilitychange', refresh);
    return () => document.removeEventListener('visibilitychange', refresh);
  }, [ready, accept]);

  const actions = useMemo(() => {
    // One request at a time, so quick clicks reach the server in order.
    const enqueue = (work: () => Promise<void>) => {
      changes.current++;
      const result = queue.current.then(work).finally(() => { changes.current++; });
      queue.current = result.catch(() => {});
      return result;
    };
    const put = (entries: Entries, date: string, entry?: Entry | null) => {
      const next = { ...entries };
      if (entry) next[date] = entry;
      else delete next[date];
      return next;
    };
    return {
      setProfile: (profile: Profile) => setStatus({ is: 'ready', profile }),
      saveDay: async (date: string, entry: Entry | null, base?: Entry) => {
        if (!sameEntry(shown.current[date], base)) {
          throw Error('This day was changed somewhere else. Copy your note, then reload.');
        }
        show(put(shown.current, date, entry));
        return enqueue(async () => {
          try {
            await putDay(date, entry, stored.current[date]);
            stored.current = put(stored.current, date, entry);
          } catch (error) {
            show(put(shown.current, date, stored.current[date]));
            throw error;
          }
        });
      },
      mergeAll: (days: Entries) => enqueue(async () => accept(await mergeDays(days))),
      replaceAll: (days: Entries) => enqueue(async () => accept(await replaceDays(days))),
      logOut: async () => {
        await queue.current;
        await api('POST', 'logout/', {});
        accept({});
        setStatus({ is: 'guest' });
      },
    };
  }, [accept, show]);

  if (status.is === 'ready') return <Context value={{ profile: status.profile, entries, ...actions }}>{children}</Context>;
  if (status.is === 'guest') return <Login onDone={load} />;
  return (
    <main className="login">
      {status.is === 'loading' ? <p role="status">Loading…</p> : (
        <div className="panel">
          <p role="alert">{status.message}</p>
          <button type="button" className="btn-primary" onClick={() => { setStatus({ is: 'loading' }); load(); }}>Try again</button>
        </div>
      )}
    </main>
  );
}

function Login({ onDone }: { onDone: () => Promise<void> }) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError('');
    try {
      await api('POST', 'login/', { username: form.get('username'), password: form.get('password') });
      await onDone();
    } catch (reason) {
      setError(errorText(reason));
      setBusy(false);
    }
  };

  return (
    <main className="login">
      <form className="panel form" onSubmit={submit}>
        <h1>Mood Pixels</h1>
        <label>Username
          <input type="text" name="username" autoComplete="username" autoCapitalize="none" autoCorrect="off" required autoFocus />
        </label>
        <label>Password
          <input type="password" name="password" autoComplete="current-password" required />
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="btn-primary" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
      </form>
    </main>
  );
}
