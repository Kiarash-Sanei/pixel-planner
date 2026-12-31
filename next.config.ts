import type { NextConfig } from 'next';

// GitHub Pages serves a project site under /<repo>. The deploy workflow passes
// that prefix in; locally the app runs at the root.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? '';

const config: NextConfig = {
  output: 'export',
  basePath,
  images: { unoptimized: true },
};

export default config;
