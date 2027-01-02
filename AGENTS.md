# Pixel

The app was called Pixel Planner, and Mood Pixels before that. The live address and the calendar event IDs keep the old names, because links and calendars depend on them.

Next.js app in `frontend/`, Django and Postgres API in `backend/`, deployed together on Vercel through `vercel.json`.

- `frontend/src/features/<name>/` holds one part of the site, `shared/` what several use, `app/` only the routes. Pages with the header are in `app/(site)/`.
- `backend/planner/services/` holds every rule and query. `api/` (the site) and `mcp/` (agents) only translate requests and call it; never put a rule in one of them alone. Services raise `Problem` with text for the reader.
- Check changes with `npm run build` in `frontend/` (it also type-checks) and `python manage.py test` in `backend/`. If the site runs in Docker (`scripts/back.sh up`, `scripts/front.sh up`), use `docker compose exec back python manage.py test`.
- `compose.yaml`, `docker/` and `scripts/` are for local development only. The live site never uses them.
- One user, created by `manage.py ensure_user`, which runs on every deploy and must never reset an existing password. Do not add sign-up.
- Every query must be scoped to `request.user`, or `agent.user` in a tool. The one exception is `api/calendar.py: feed`, where the secret token stands in for the login.
- Event times are wall-clock times without a time zone. Dates are local `YYYY-MM-DD` keys from `shared/lib/dates.ts`; never derive them from the current time with `toISOString()`. The server runs in UTC, so ask `services/clock.py` what today is.
- Show dates only through `useCalendar()`, which is Gregorian or Jalali as the user chose, and pick them with `shared/ui/DateField.tsx`, never the browser's own date fields.
- A repeating event is one row, expanded in `Event.occurrences`. Event ends are exclusive. `done_dates` and `skipped_dates` hold occurrence start dates.
- Tasks are not tied to a day. They may wait for each other but never in a circle, and can't be done while one they wait for is open.
- Sleep is calculated from the events in `services/sleep.py`, by the day of waking up. Store only corrections made by hand, never calculated nights.
- A reading day holds the page reached, not the pages read. Pages never go down from one day to the next.
- Every new feature ships with its MCP tool. `tests/test_coverage.py` fails until each new route, form field and button is in its lists.
- Tools must check permissions, return what was there before a change, and never show diary or date text without Private. Never log text, only which day or event changed.
- API paths end with a slash.
- Pixel's messages and comments are fixed rules in `services/assistant.py`, never AI. They wait for enough data, show their evidence and never mention diary or date details. A new kind of change needs its comment there and its action in `features/assistant/assistant.ts`.
- All data lives in the database. Do not store it in the browser or add JSON files for it. A new table or field must also go into `services/backup.py`. The year PNG must never contain notes, tags or titles.
- The diary is HTML. Only show it through `features/diary/RichText.tsx`, which drops unknown tags; never inject it into the page.
- Dark theme only. Use the color variables in `styles/base.css`.
