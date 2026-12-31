# Mood Pixels

Next.js frontend at the root, Django and Postgres API in `backend/`, deployed together on Vercel through `vercel.json`.

- Check changes with `npm run build` (it also type-checks) and `python manage.py test` in `backend/`.
- One user, created by `manage.py ensure_user`, which runs on every deploy and must never reset an existing password. Do not add sign-up.
- Every query must be scoped to `request.user`. The one exception is `calendar_feed`, where the secret token stands in for the login.
- Event times are wall-clock times without a time zone. Dates are local `YYYY-MM-DD` keys from `lib/dates.ts`; never derive them from the current time with `toISOString()`.
- A repeating event is one row, expanded in `Event.occurrences`. Event ends are exclusive. `done_dates` and `skipped_dates` hold occurrence start dates.
- API paths end with a slash.
- All data lives in the database. Do not store it in the browser or add JSON files for it. The year PNG must never contain notes, tags or titles.
- The diary is HTML. Only show it through `components/RichText.tsx`, which drops unknown tags; never inject it into the page.
- Dark theme only. Use the color variables in `app/globals.css`.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
