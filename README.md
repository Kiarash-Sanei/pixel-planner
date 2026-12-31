# Mood Pixels

A private daily planner and mood tracker. Plan any day from 00:00 to 24:00, log how it felt, and watch the year fill with color.

## Features

- **Day planner** at `/YYYY-MM-DD/`: add events by clicking or dragging, move and resize them, all-day and multi-day events, colors, location, description, and daily, weekly, monthly or yearly repeats that can be changed one at a time or as a series
- **Mood log**: five moods, up to 5 tags and a 140-character note per day
- **Year and month views** with mood filters, streak, average and top tag
- **Mood backups** as JSON, and the year as a PNG without notes or tags
- **Login** for one user. There is no sign-up

## How it fits together

| Path | Contents |
|---|---|
| `app/`, `components/`, `lib/` | Next.js and React frontend |
| `backend/` | Django API under `/api/`, with Postgres |
| `vercel.json` | Runs both as one Vercel project on one domain |

## Development

Requires Node.js 20.9+, Python 3.12+ and Postgres.

Backend:

```sh
createdb mood_pixels
cd backend
cp .env.example .env   # then set DATABASE_URL and APP_PASSWORD
python3 -m venv .venv
.venv/bin/pip install "django>=6.1,<6.2" "dj-database-url>=3,<4" "psycopg[binary]>=3.3,<4"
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

Deploys to Vercel. Each build runs the migrations and creates or updates the user.

| Variable | Value |
|---|---|
| `DATABASE_URL` | Postgres connection string |
| `SECRET_KEY` | Long random string |
| `ALLOWED_HOSTS` | Domains the API answers on, separated by commas |
| `APP_USERNAME`, `APP_PASSWORD` | The login. Changing the password takes effect on the next deploy |

## API

All paths need a login except the first three. Send the `csrftoken` cookie back as `X-CSRFToken` on writes.

| Method and path | Purpose |
|---|---|
| `GET /api/me/` | Current user, or `null` |
| `POST /api/login/`, `POST /api/logout/` | Log in and out |
| `GET`, `POST`, `PUT /api/days/` | Read, merge or replace all moods |
| `PUT`, `DELETE /api/days/<date>/` | Change one day's mood |
| `GET /api/events/?from=&to=` | Event occurrences in a date range |
| `POST /api/events/` | Create an event |
| `PUT`, `DELETE /api/events/<id>/?occurrence=&scope=` | Change an event, one occurrence (`scope=this`) or the series |

## Credits

A React and Next.js rewrite of [Mood Pixels by TaiOne](https://github.com/peterkuo/mood-pixels), released under the [MIT License](LICENSE).
