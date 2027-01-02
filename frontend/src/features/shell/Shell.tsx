'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState, type ReactNode } from 'react';
import ProfileMenu from '@/features/account/ProfileMenu';
import { useSession } from '@/features/account/SessionProvider';
import Assistant from '@/features/assistant/Assistant';
import SearchDialog from '@/features/search/SearchDialog';
import { errorText } from '@/shared/lib/api';
import { Search } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import HelpDialog from './HelpDialog';

const PAGES = { '/': 'Calendar', '/tasks/': 'Tasks', '/books/': 'Books', '/habits/': 'Habits', '/review/': 'Review' };

/** Header, account actions and Help, around every page. */
export default function Shell({ children }: { children: ReactNode }) {
  const { entries, mergeAll, replaceAll, logOut } = useSession();
  const { notify, offerUndo } = useNotices();
  const path = usePathname().replace(/\/*$/, '/');
  const [helping, setHelping] = useState(false);

  const [searching, setSearching] = useState(false);

  // "/" opens the search, unless something is being typed or a dialog is open.
  useEffect(() => {
    const open = (event: KeyboardEvent) => {
      const typing = (event.target as HTMLElement).closest?.('input, textarea, [contenteditable="true"], dialog');
      if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey || typing) return;
      event.preventDefault();
      setSearching(true);
    };
    document.addEventListener('keydown', open);
    return () => document.removeEventListener('keydown', open);
  }, []);

  const attempt = async (work: () => Promise<unknown>) => {
    try {
      await work();
    } catch (error) {
      notify(errorText(error), 6000);
    }
  };

  const clearAll = () => attempt(async () => {
    setHelping(false);
    if (!Object.keys(entries).length) return notify('There are no moods to clear.');
    await replaceAll({});
    offerUndo('All moods cleared', () => mergeAll(entries));
  });

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand"><Link href="/">Pixel</Link></div>
        <nav className="site-nav" aria-label="Pages">
          {Object.entries(PAGES).map(([href, name]) => (
            <Link key={href} href={href} aria-current={path === href ? 'page' : undefined}>{name}</Link>
          ))}
        </nav>
        <div className="header-actions">
          <button type="button" className="icon-btn" aria-label="Search" aria-haspopup="dialog" title="Search (/)" onClick={() => setSearching(true)}><Search /></button>
          <button id="help" type="button" aria-label="Help" aria-haspopup="dialog" onClick={() => setHelping(true)}>?</button>
          <ProfileMenu onLogOut={() => attempt(logOut)} />
        </div>
      </header>
      {children}
      <Assistant />
      {searching && <SearchDialog onClose={() => setSearching(false)} />}
      {helping && <HelpDialog onClose={() => setHelping(false)} onClearAll={clearAll} />}
    </main>
  );
}
