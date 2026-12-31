'use client';

import { useRef, useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { useNotices } from '@/shared/ui/Notices';
import Avatar from './Avatar';
import { deleteAvatar, saveNames, uploadAvatar } from './profile';
import { useSession } from './SessionProvider';

export default function ProfileDialog({ onClose }: { onClose: () => void }) {
  const { profile, setProfile } = useSession();
  const { notify } = useNotices();
  const { busy, error, run } = useRequest();
  const [name, setName] = useState(profile.name);
  const [nickname, setNickname] = useState(profile.nickname);
  const file = useRef<HTMLInputElement>(null);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      setProfile(await saveNames({ name, nickname }));
      notify('Profile saved');
      onClose();
    });
  };

  return (
    <Dialog title="Edit profile" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <div className="avatar-row">
          <Avatar profile={profile} large />
          <div className="dialog-btn-row">
            <button type="button" className="btn-soft-sm" disabled={busy} onClick={() => file.current?.click()}>
              {profile.avatar ? 'Change picture' : 'Add picture'}
            </button>
            {profile.avatar && (
              <button type="button" className="btn-soft-sm" disabled={busy}
                onClick={() => run(async () => setProfile(await deleteAvatar()))}>Remove picture</button>
            )}
          </div>
          <input ref={file} type="file" accept="image/*" hidden aria-label="Picture" onChange={event => {
            const picked = event.target.files?.[0];
            event.target.value = '';
            if (picked) run(async () => setProfile(await uploadAvatar(picked)));
          }} />
        </div>
        <label>Name
          <input type="text" dir="auto" maxLength={100} autoComplete="name" value={name} onChange={e => setName(e.target.value)} />
        </label>
        <label>Nickname
          <input type="text" dir="auto" maxLength={50} autoComplete="nickname" value={nickname} onChange={e => setNickname(e.target.value)} />
        </label>
        <FormError>{error}</FormError>
        <button type="submit" className="btn-primary" disabled={busy}>Save</button>
      </form>
    </Dialog>
  );
}
