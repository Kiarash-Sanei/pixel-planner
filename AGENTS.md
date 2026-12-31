# Mood Pixels

English-only React and Next.js app, exported as static files and served by GitHub Pages under `/mood-pixels`.

- Check changes with `npm run build` (it also type-checks).
- Keep it fully static: no API routes, server actions or runtime server features.
- Mood data never leaves the browser. No analytics or external requests.
- `lib/store.ts` is the only place that touches `localStorage`. Keep the key and format compatible with existing data and backups.
- Dates are local `YYYY-MM-DD` keys from `lib/dates.ts`. Never derive them with `toISOString()`.
- The year PNG must never contain notes or tags.
- Files in `public/` need `asset()` from `lib/site.ts`, so URLs include the Pages prefix.
