# Mood Pixels

English-only React and Next.js app, exported as static files and served by GitHub Pages under `/mood-pixels`.

- Check changes with `npm run build` (it also type-checks).
- Keep it fully static: no API routes, server actions or runtime server features.
- Mood data never leaves the browser. No analytics or external requests.
- `lib/store.ts` is the only place that touches `localStorage`. Keep the key and format compatible with existing data and backups.
- Dates are local `YYYY-MM-DD` keys from `lib/dates.ts`. Never derive them with `toISOString()`.
- The year PNG must never contain notes or tags.
- Files in `public/` need `asset()` from `lib/site.ts`, so URLs include the Pages prefix.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
