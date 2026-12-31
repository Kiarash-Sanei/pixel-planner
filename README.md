# Mood Pixels

A private daily planner, diary and mood tracker. Plan any day from 00:00 to 24:00, write about it, log how it felt, and watch the year fill with color.

Live at https://mood-pixels-nine.vercel.app (login required).

## Features

- **Day planner** at `/YYYY-MM-DD/`: add events by clicking or dragging, move and resize them, location, description, and daily, weekly, monthly or yearly repeats that can be changed one at a time or as a series
- **Serious or fun**: every event is one or the other. Mark it as done to count its hours per day and year
- **Diary**: rich text and emoji for each day, saved as you type
- **Dates**: mark a day as a date with a person, a description and its events
- **Mood log** on the day page: five moods, up to 5 tags and a 140-character note
- **Jalali dates** next to the Gregorian ones
- **Year and month views** with mood filters, streak, average, top tag, hours done and hearts on dates
- **Google Calendar**: subscribe to all events, or a range of dates, through a secret link that can be turned off
- **Mood backups** as JSON, and the year as a PNG with hours done, without notes, tags or titles
- **Profile** with a picture, name, nickname and password change
- **Login** for one user. There is no sign-up

## How it fits together

| Path | Contents |
|---|---|
| `app/`, `components/`, `lib/` | Next.js and React frontend |
| `backend/` | Django API under `/api/`, with Postgres |
| `vercel.json` | Runs both as one Vercel project on one domain |
| `old-site/` | Forwards the old GitHub Pages address to the live site |

## Development

Requires Node.js 20.9+, Python 3.12+ and Postgres.

Backend:

```sh
createdb mood_pixels
cd backend
cp .env.example .env   # then set DATABASE_URL and APP_PASSWORD
python3 -m venv .venv
.venv/bin/pip install "django>=6.1,<6.2" "dj-database-url>=3,<4" "psycopg[binary]>=3.3,<4" tzdata
.venv/bin/python manage.py migrate
.venv/bin/python manage.py ensure_user
.venv/bin/python manage.py runserver 8000
```

Frontend, in another terminal:

```sh
npm install
npm run dev
```

Then open http://localhost:3000. Run the API tests with `.venv/bin/python manage.py test` in `backend/`.

## Deployment

Deploys to Vercel. Each build runs the migrations and creates the user if there is none.

| Variable | Value |
|---|---|
| `DATABASE_URL` | Postgres connection string |
| `SECRET_KEY` | Long random string |
| `ALLOWED_HOSTS` | Domains the API answers on, separated by commas |
| `APP_USERNAME`, `APP_PASSWORD` | The login to create. Later password changes happen in the app |

Forgot the password? Set `APP_PASSWORD` and run `python manage.py ensure_user --reset-password` with the production `DATABASE_URL`.

## Database

| Table | One row per | Main fields |
|---|---|---|
| `auth_user` | user | username, password hash |
| `planner_profile` | user | name, nickname, avatar, calendar_token, calendar_zone, calendar_from, calendar_to |
| `planner_day` | user and date | mood 1–5, tags, note |
| `planner_diaryentry` | user and date | text (HTML) |
| `planner_dateplan` | user and date | person, description |
| `planner_event` | event or series | title, description, location, kind, part_of_date, starts_at, ends_at, repeat, repeat_until, skipped_dates, done_dates |

## API

All paths need a login except the first three and the calendar feed. Send the `csrftoken` cookie back as `X-CSRFToken` on writes.

| Method and path | Purpose |
|---|---|
| `GET /api/me/` | Current user, or `null` |
| `POST /api/login/`, `POST /api/logout/` | Log in and out |
| `PUT /api/profile/` | Change name and nickname |
| `GET`, `PUT`, `DELETE /api/profile/avatar/` | The picture, sent as a base64 JPEG |
| `PUT /api/profile/password/` | Change the password |
| `GET`, `POST`, `DELETE /api/calendar/` | Read, turn on or turn off the calendar link |
| `GET /api/calendar/<token>/` | The chosen events as iCalendar |
| `GET`, `POST`, `PUT /api/days/` | Read, merge or replace all moods |
| `PUT`, `DELETE /api/days/<date>/` | Change one day's mood |
| `GET`, `PUT /api/diary/<date>/` | Read or write a day's diary |
| `GET /api/dates/?from=&to=` | Dates in a range |
| `PUT`, `DELETE /api/dates/<date>/` | Change a day's date |
| `GET /api/events/?from=&to=` | Event occurrences in a date range |
| `POST /api/events/` | Create an event |
| `PUT`, `DELETE /api/events/<id>/?occurrence=&scope=` | Change an event, one occurrence (`scope=this`) or the series |
| `PUT /api/events/<id>/done/?occurrence=` | Mark one occurrence as done or not |
| `GET /api/hours/?from=&to=` | Minutes done per day, serious and fun |

## Credits

A React and Next.js rewrite of [Mood Pixels by TaiOne](https://github.com/peterkuo/mood-pixels), released under the [MIT License](LICENSE).
