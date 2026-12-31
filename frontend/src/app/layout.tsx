import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import SessionProvider from '@/features/account/SessionProvider';
import Shell from '@/features/shell/Shell';
import NoticesProvider from '@/shared/ui/Notices';
import { THEME } from '@/shared/lib/theme';
import '@/styles/index.css';

export const metadata: Metadata = {
  title: 'Mood Pixels',
  description: 'A private daily planner, diary and mood tracker.',
  manifest: '/manifest.webmanifest',
  icons: { icon: '/icons/app-192.png', apple: '/icons/app-180.png' },
  appleWebApp: { capable: true, title: 'Mood Pixels' },
};

export const viewport: Viewport = { themeColor: THEME.bg, viewportFit: 'cover' };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <NoticesProvider>
          <SessionProvider>
            <Shell>{children}</Shell>
          </SessionProvider>
        </NoticesProvider>
      </body>
    </html>
  );
}
