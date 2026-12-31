'use client';

import type { FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { useNotices } from '@/shared/ui/Notices';
import { changePassword } from './profile';
import { useSession } from './SessionProvider';

export default function PasswordDialog({ onClose }: { onClose: () => void }) {
  const { profile } = useSession();
  const { notify } = useNotices();
  const { busy, error, setError, run } = useRequest();

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const [current, next, again] = ['current', 'new', 'again'].map(key => String(form.get(key)));
    if (next !== again) return setError('The new passwords do not match.');
    run(async () => {
      await changePassword(current, next);
      notify('Password changed. Other devices were logged out and agents disconnected.', 5000);
      onClose();
    });
  };

  return (
    <Dialog title="Change password" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <input type="text" name="username" autoComplete="username" value={profile.username} readOnly hidden />
        <label>Current password
          <input type="password" name="current" autoComplete="current-password" required />
        </label>
        <label>New password
          <input type="password" name="new" autoComplete="new-password" minLength={8} required />
        </label>
        <label>New password again
          <input type="password" name="again" autoComplete="new-password" minLength={8} required />
        </label>
        <FormError>{error}</FormError>
        <button type="submit" className="btn-primary" disabled={busy}>Change password</button>
      </form>
    </Dialog>
  );
}
