'use client';

import type { FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import { api } from '@/shared/lib/api';
import { SITE } from '@/shared/lib/site';
import FormError from '@/shared/ui/FormError';

/** Shown instead of the page until someone logs in. */
export default function LoginForm({ onDone }: { onDone: () => Promise<void> }) {
  const { busy, error, run } = useRequest();

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    run(async () => {
      await api('POST', 'login/', { username: form.get('username'), password: form.get('password') });
      await onDone();
    });
  };

  return (
    <main className="login">
      <form className="panel form" onSubmit={submit}>
        <h1>{SITE.name}</h1>
        <p className="chart-hint">{SITE.tagline}</p>
        <label>Username
          <input type="text" name="username" autoComplete="username" autoCapitalize="none" autoCorrect="off" required autoFocus />
        </label>
        <label>Password
          <input type="password" name="password" autoComplete="current-password" required />
        </label>
        <FormError>{error}</FormError>
        <button type="submit" className="btn-primary" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
      </form>
    </main>
  );
}
