const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;

export const SITE = {
  name: 'Pixel Planner',
  tagline: 'Plan your days, keep a diary, and watch the year fill with color.',
  description: 'A private daily planner, diary and mood tracker. Plan any day hour by hour, write about it, log how it felt, and let AI agents like Claude and ChatGPT help.',
  url: process.env.SITE_URL?.replace(/\/+$/, '') || (host ? `https://${host}` : 'http://localhost:3000'),
};
