import type { MetadataRoute } from 'next';
import { SITE } from '@/shared/lib/site';
import { THEME } from '@/shared/lib/theme';

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: SITE.name,
    short_name: SITE.name,
    description: SITE.description,
    lang: 'en',
    categories: ['productivity', 'lifestyle'],
    id: '/',
    start_url: '/',
    scope: '/',
    display: 'standalone',
    background_color: THEME.bg,
    theme_color: THEME.bg,
    icons: [
      { src: '/icon.svg', sizes: 'any', type: 'image/svg+xml' },
      { src: '/icons/192/', sizes: '192x192', type: 'image/png' },
      { src: '/icons/512/', sizes: '512x512', type: 'image/png' },
      { src: '/icons/512/', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
    ],
  };
}
