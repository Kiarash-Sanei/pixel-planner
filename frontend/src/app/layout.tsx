import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import SessionProvider from '@/features/account/SessionProvider';
import NoticesProvider from '@/shared/ui/Notices';
import { SITE } from '@/shared/lib/site';
import { THEME } from '@/shared/lib/theme';
import '@/styles/index.css';

export const metadata: Metadata = {
  metadataBase: new URL(SITE.url),
  title: { default: `${SITE.name}: daily planner, diary and mood tracker`, template: `%s · ${SITE.name}` },
  description: SITE.description,
  applicationName: SITE.name,
  appleWebApp: { capable: true, title: SITE.name },
  openGraph: { type: 'website', siteName: SITE.name, title: SITE.name, description: SITE.tagline, url: '/', locale: 'en_US' },
  twitter: { card: 'summary_large_image' },
};

export const viewport: Viewport = { themeColor: THEME.bg, viewportFit: 'cover' };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <NoticesProvider>
          <SessionProvider>
            {children}
          </SessionProvider>
        </NoticesProvider>
      </body>
    </html>
  );
}
