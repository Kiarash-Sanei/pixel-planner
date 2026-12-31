'use client';

import { useRef, useState, type FormEvent } from 'react';
import { errorText } from '@/shared/lib/api';
import { Key, LogOut, User } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import { changePassword, deleteAvatar, saveNames, shownName, uploadAvatar, type Profile } from './profile';
import { useSession } from './SessionProvider';

function Avatar({ profile, large }: { profile: Profile; large?: boolean }) {
  const className = large ? 'avatar avatar-large' : 'avatar';
  // eslint-disable-next-line @next/next/no-img-element -- private and already tiny, so there is nothing to optimize
  if (profile.avatar) return <img className={className} src={profile.avatar} alt="" />;
  return <span className={className} aria-hidden="true">{[...shownName(profile)][0].toUpperCase()}</span>;
}

/** The avatar in the header, its menu, and the two dialogs it opens. */
export default function ProfileMenu({ onLogOut }: { onLogOut: () => void }) {
  const { profile } = useSession();
  const menu = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState<'profile' | 'password' | null>(null);
  const choose = (action: () => void) => () => {
    menu.current?.hidePopover();
    action();
  };

  return (
    <>
      <button type="button" className="avatar-button" popoverTarget="profile-menu" aria-label={`Profile: ${shownName(profile)}`}>
        <Avatar profile={profile} />
      </button>
      <div id="profile-menu" ref={menu} popover="auto" className="menu profile-menu">
        <div className="profile-who">
          <Avatar profile={profile} />
          <div>
            <strong dir="auto">{shownName(profile)}</strong>
            <span dir="auto">{[profile.name !== shownName(profile) && profile.name, profile.username].filter(Boolean).join(' · ')}</span>
          </div>
        </div>
        <button type="button" className="menu-item" onClick={choose(() => setOpen('profile'))}><User />Edit profile</button>
        <button type="button" className="menu-item" onClick={choose(() => setOpen('password'))}><Key />Change password</button>
        <button type="button" className="menu-item" onClick={choose(onLogOut)}><LogOut />Log out</button>
      </div>
      {open === 'profile' && <ProfileDialog onClose={() => setOpen(null)} />}
      {open === 'password' && <PasswordDialog onClose={() => setOpen(null)} />}
    </>
  );
}

const showModal = (node: HTMLDialogElement | null) => {
  if (node && !node.open) node.showModal();
};

/** Runs a form's request, tracking whether it is busy and what went wrong. */
function useWork() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(errorText(reason));
    }
    setBusy(false);
  };
  return { busy, error, setError, run };
}

function ProfileDialog({ onClose }: { onClose: () => void }) {
  const { profile, setProfile } = useSession();
  const { notify } = useNotices();
  const { busy, error, run } = useWork();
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
    <dialog ref={showModal} onClose={onClose} aria-labelledby="profile-title">
      <form className="form" onSubmit={submit}>
        <div className="dialog-head">
          <h2 id="profile-title">Edit profile</h2>
          <button type="button" aria-label="Close" onClick={onClose}>×</button>
        </div>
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
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="btn-primary" disabled={busy}>Save</button>
      </form>
    </dialog>
  );
}

function PasswordDialog({ onClose }: { onClose: () => void }) {
  const { profile } = useSession();
  const { notify } = useNotices();
  const { busy, error, setError, run } = useWork();

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const [current, next, again] = ['current', 'new', 'again'].map(key => String(form.get(key)));
    if (next !== again) return setError('The new passwords do not match.');
    run(async () => {
      await changePassword(current, next);
      notify('Password changed. Other devices were logged out.', 5000);
      onClose();
    });
  };

  return (
    <dialog ref={showModal} onClose={onClose} aria-labelledby="password-title">
      <form className="form" onSubmit={submit}>
        <div className="dialog-head">
          <h2 id="password-title">Change password</h2>
          <button type="button" aria-label="Close" onClick={onClose}>×</button>
        </div>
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
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="btn-primary" disabled={busy}>Change password</button>
      </form>
    </dialog>
  );
}
