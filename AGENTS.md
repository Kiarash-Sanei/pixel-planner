# Mood Pixels

Next.js app in `frontend/`, Django and Postgres API in `backend/`, deployed together on Vercel through `vercel.json`.

- Check changes with `npm run build` in `frontend/` (it also type-checks) and `python manage.py test` in `backend/`.
- One user, created by `manage.py ensure_user`, which runs on every deploy and must never reset an existing password. Do not add sign-up.
- Every query must be scoped to `request.user`. The one exception is `calendar_feed`, where the secret token stands in for the login.
- Event times are wall-clock times without a time zone. Dates are local `YYYY-MM-DD` keys from `shared/lib/dates.ts`; never derive them from the current time with `toISOString()`.
- A repeating event is one row, expanded in `Event.occurrences`. Event ends are exclusive. `done_dates` and `skipped_dates` hold occurrence start dates.
- Every new feature ships with its MCP tool. `tests/test_coverage.py` fails until each new route, form field and button is in its lists.
- API paths end with a slash.
- All data lives in the database. Do not store it in the browser or add JSON files for it. The year PNG must never contain notes, tags or titles.
- The diary is HTML. Only show it through `features/diary/RichText.tsx`, which drops unknown tags; never inject it into the page.
- Dark theme only. Use the color variables in `styles/base.css`.
