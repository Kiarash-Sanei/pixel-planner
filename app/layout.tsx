import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { asset } from '@/lib/site';
import './globals.css';

const description =
  'A calm, 100% local daily mood tracker and Year in Pixels heatmap. No account, no cloud, no ads.';

export const metadata: Metadata = {
  title: 'Mood Pixels',
  description,
  manifest: asset('/manifest.webmanifest'),
  icons: { icon: asset('/icons/app-192.png'), apple: asset('/icons/app-180.png') },
  appleWebApp: { capable: true, title: 'Mood Pixels' },
  openGraph: { type: 'website', title: 'Mood Pixels', description },
};

export const viewport: Viewport = { themeColor: '#f5f3ec', viewportFit: 'cover' };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
