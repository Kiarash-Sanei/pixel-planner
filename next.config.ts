import type { NextConfig } from 'next';

const config: NextConfig = {
  // Day URLs look like /2026-12-31/, and Django's API paths end in a slash too.
  trailingSlash: true,
  // On Vercel, vercel.json routes /api to Django. Elsewhere, proxy to a local one.
  rewrites: async () => process.env.VERCEL ? [] : [{
    source: '/api/:path*',
    destination: `${process.env.BACKEND_URL ?? 'http://127.0.0.1:8000'}/api/:path*/`,
  }],
};

export default config;
