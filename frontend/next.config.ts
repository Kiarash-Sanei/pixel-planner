import type { NextConfig } from 'next';

const config: NextConfig = {
  // Day URLs look like /2026-12-31/, and Django's API paths end in a slash too.
  trailingSlash: true,
  // On Vercel, vercel.json routes these to Django. Elsewhere, proxy to a local one.
  rewrites: async () => {
    const backend = process.env.BACKEND_URL ?? 'http://127.0.0.1:8000';
    return process.env.VERCEL ? [] : [
      { source: '/api/:path*', destination: `${backend}/api/:path*/` },
      { source: '/.well-known/:path*', destination: `${backend}/.well-known/:path*/` },
    ];
  },
  // No other site may show this one in a frame, so it can't trick someone into pressing Allow.
  headers: async () => [{
    source: '/:path*',
    headers: [
      { key: 'Content-Security-Policy', value: "frame-ancestors 'none'" },
      { key: 'Referrer-Policy', value: 'same-origin' },
    ],
  }],
};

export default config;
