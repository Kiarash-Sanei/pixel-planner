const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;

export const SITE = {
  name: 'Pixel',
  tagline: 'Plan your days, build habits, keep a diary, and watch the year fill with color.',
  description: 'A private daily planner, diary, habit and mood tracker. Plan any day hour by hour, track tasks, sleep and books, and see what goes with your good days.',
  url: process.env.SITE_URL?.replace(/\/+$/, '') || (host ? `https://${host}` : 'http://localhost:3000'),
};
