'use client';

import { useRef, useState } from 'react';
import AgentsDialog from '@/features/agents/AgentsDialog';
import { SWITCH } from '@/features/assistant/assistant';
import { Archive, Key, LogOut, Robot, Smile, User } from '@/shared/ui/icons';
import Avatar from './Avatar';
import BackupDialog from './BackupDialog';
import PasswordDialog from './PasswordDialog';
import { shownName } from './profile';
import ProfileDialog from './ProfileDialog';
import { useSession } from './SessionProvider';

/** The avatar in the header, its menu, and the dialogs it opens. */
export default function ProfileMenu({ onLogOut }: { onLogOut: () => void }) {
  const { profile } = useSession();
  const menu = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState<'profile' | 'password' | 'agents' | 'backup' | null>(null);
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
        <button type="button" className="menu-item" onClick={choose(() => setOpen('agents'))}><Robot />Connected agents</button>
        <button type="button" className="menu-item" onClick={choose(() => window.dispatchEvent(new Event(SWITCH)))}><Smile />Show or hide Pixel</button>
        <button type="button" className="menu-item" onClick={choose(() => setOpen('backup'))}><Archive />Export and restore</button>
        <button type="button" className="menu-item" onClick={choose(onLogOut)}><LogOut />Log out</button>
      </div>
      {open === 'profile' && <ProfileDialog onClose={() => setOpen(null)} />}
      {open === 'password' && <PasswordDialog onClose={() => setOpen(null)} />}
      {open === 'backup' && <BackupDialog onClose={() => setOpen(null)} />}
      {open === 'agents' && <AgentsDialog onClose={() => setOpen(null)} />}
    </>
  );
}
