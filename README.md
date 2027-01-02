# Pixel

A private daily planner, task board, diary, habit and mood tracker. Plan any day from 00:00 to 24:00, write about it, log how it felt, track sleep, habits and books, and watch the year fill with color. Pixel, a small character in the corner, comments on what you do and points out what matters, by fixed rules and without AI. AI agents such as Claude and ChatGPT can do all of it for you.

Live at https://pixel-planner-app.vercel.app (login required).

## Features

- **Day planner** at `/YYYY-MM-DD/`: add events by clicking or dragging, move and resize them, location, description, and repeats on chosen weekdays or every few days, weeks, months or years that can be changed one at a time or as a series
- **Serious or fun**: every event is one or the other. Mark it as done to count its hours per day and year
- **Diary**: rich text and emoji for each day, saved as you type
- **Dates**: mark a day as a date with a person, a description and its events
- **Mood log** on the day page: five moods, up to 5 tags and a 140-character note
- **Tasks** on their own board at `/tasks/`, not tied to a day: a name, an optional due date and the tasks each one waits for. A task can be marked as done once those are. Drag a task onto a day, or choose “Plan it”, to make time for it. Finishing that event offers to finish the task. Due and late tasks show on the day page
- **Hours of sleep** for each day, from the end of the last event the day before to the start of the day's first event. Gaps over 16 hours are ignored. Correct it by hand on the day page
- **Books** at `/books/`: a name, a number of pages the page reached each day and an optional target date. Shows your pace, when you'll finish and how much to read a day
- **Habits** at `/habits/`: mark them on the day page, with a streak and a year of pixels for each
- **Weekly review** at `/review/`: the week in numbers next to the one before, and room for your thoughts
- **Patterns**: what goes together with your mood, such as sleep, tags, habits and done hours, and when you finish what you plan. Shown only with enough days, each with the days behind it
- **On this day**: the same day in earlier years
- **Search** everything with `/`
- **Pixel**, the character: comments on every change, and up to three messages with the numbers behind them and a button to act. Dismiss one, silence a kind, or hide it in the profile menu. It never quotes the diary or dates
- **Export and restore** everything as one JSON file
- **Jalali or Gregorian** as the main calendar, with the other one next to it. Switch with the button above the calendar. Views, titles, the date picker, the year PNG and “On this day” follow it
- **Year and month views** with mood filters, streak, average, top tag, hours done and hearts on dates
- **Google Calendar**: subscribe to all events, or a range of dates, through a secret link that can be turned off
- **The year as a PNG** with hours done and hours of sleep, without notes, tags or titles
- **AI agents**: an [MCP](https://modelcontextprotocol.io) server with 66 tools covers everything on the site. You choose what each agent may do, see what it changed, and can disconnect it. See [Connect an AI agent](docs/mcp.md)
- **Profile** with a picture, name, nickname and password change
- **Login** for one user. There is no sign-up

## How it fits together

| Path | Contents |
|---|---|
| `frontend/src/app/` | Next.js pages, icon, social image and manifest |
| `frontend/src/features/` | One folder per part of the site: `calendar`, `planner`, `tasks`, `sleep`, `books`, `habits`, `review`, `assistant`, `search`, `diary`, `moods`, `account`, `agents` and so on |
| `frontend/src/shared/`, `styles/` | Helpers and controls that several features use, and the CSS |
| `backend/planner/services/` | What the app does and its rules. The API and the agent tools both call these |
| `backend/planner/api/` | The site's JSON API and the agents' login |
| `backend/planner/mcp/` | The MCP server and its tools |
| `docs/mcp.md` | How to connect an AI agent |
| `scripts/`, `docker/`, `compose.yaml` | Run the site, API and database on your computer with Docker |
| `vercel.json` | Runs both as one Vercel project on one domain |
| `old-site/` | Forwards the old GitHub Pages address to the live site |

## Development

### With Docker

Copy `backend/.env.example` to `backend/.env` and set `APP_PASSWORD`, then:

| Command | What it does |
|---|---|
| `./scripts/back.sh up` | Start the API and its database, run the migrations and create the user |
| `./scripts/front.sh up` | Start the site at http://localhost:3000 |
| `./scripts/back.sh down`, `./scripts/front.sh down` | Stop them. The data is kept |
| `./scripts/back.sh logs`, `./scripts/front.sh logs` | Follow the logs |

Code changes apply at once. Run `up` again after changing dependencies, and `down` then `up` after adding a migration or editing `.env`. Docker uses its own database, not the one in `DATABASE_URL`. Run the tests with `docker compose exec back python manage.py test`. To delete the data too, stop both and run `docker compose down --volumes`.

### Without Docker

Requires Node.js 20.9+, Python 3.12+ and Postgres.

Backend:

```sh
createdb pixel
cd backend
cp .env.example .env   # then set DATABASE_URL and APP_PASSWORD
python3 -m venv .venv
.venv/bin/pip install $(.venv/bin/python -c "import tomllib; print(*(d.replace(' ', '') for d in tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))")
.venv/bin/python manage.py migrate
.venv/bin/python manage.py ensure_user
.venv/bin/python manage.py runserver 8000
```

Frontend, in another terminal:

```sh
cd frontend
npm install
npm run dev
```

Then open http://localhost:3000. Run `.venv/bin/python manage.py test` in `backend/` for the tests, and `npm run build` in `frontend/` to check the types. Agents on your computer can use `http://localhost:3000/api/mcp/`.

## Deployment

Deploys to Vercel. Each build runs the migrations and creates the user if there is none.

| Variable | Value |
|---|---|
| `DATABASE_URL` | Postgres connection string |
| `SECRET_KEY` | Long random string |
| `ALLOWED_HOSTS` | Domains the API answers on, separated by commas |
| `SITE_URL` | Optional. The main address, such as `https://pixel-planner-app.vercel.app`. Defaults to the one Vercel picks |
| `APP_USERNAME`, `APP_PASSWORD` | The login to create. Later password changes happen in the app |

Forgot the password? Set `APP_PASSWORD` and run `python manage.py ensure_user --reset-password` with the production `DATABASE_URL`.

## Database

| Table | One row per | Main fields |
|---|---|---|
| `auth_user` | user | username, password hash |
| `planner_profile` | user | name, nickname, avatar, time_zone, main_calendar, calendar_token, calendar_zone, calendar_from, calendar_to, assistant_on, assistant_quiet |
| `planner_day` | user and date | mood 1–5, tags, note |
| `planner_diaryentry` | user and date | text (HTML) |
| `planner_dateplan` | user and date | person, description |
| `planner_task` | task | name, due, done_at |
| `planner_task_waits_for` | task and a task it waits for | from_task, to_task |
| `planner_sleepcorrection` | user and date with sleep corrected by hand | minutes. Other nights are calculated, not stored |
| `planner_book` | book | name, pages, target |
| `planner_readingday` | book and date | page reached |
| `planner_habit` | habit | name |
| `planner_habitday` | habit and date it was done | |
| `planner_reflection` | user and week | the Monday, text |
| `planner_dismissedmessage` | message of Pixel's that was dismissed | key |
| `planner_clearedday` | mood that was cleared | code to restore it, date, mood, tags, note |
| `planner_agentconnection` | connected agent | permissions, last_used_at |
| `planner_agentaction` | change by an agent | agent, tool, target, at |
| `planner_throttle` | limited action | how often it happened lately |
| `oauth2_provider_*` | agent, code or token | tokens are stored as hashes only |
| `planner_event` | event or series | title, description, location, kind, part_of_date, starts_at, ends_at, repeat, every, weekdays, repeat_until, skipped_dates, done_dates, task |

## API

All paths need a login except the first three, the calendar feed and the ones agents use to connect. Send the `csrftoken` cookie back as `X-CSRFToken` on writes.

| Method and path | Purpose |
|---|---|
| `GET /api/me/` | Current user, or `null` |
| `POST /api/login/`, `POST /api/logout/` | Log in and out |
| `PUT /api/profile/` | Change name and nickname |
| `GET`, `PUT`, `DELETE /api/profile/avatar/` | The picture, sent as a base64 JPEG |
| `PUT /api/profile/zone/` | Save the browser's time zone |
| `PUT /api/profile/calendar/` | Make `gregorian` or `jalali` the main calendar |
| `PUT /api/profile/password/` | Change the password, log out other devices and disconnect agents |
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
| `GET`, `POST /api/tasks/` | Read all tasks or create one |
| `PUT`, `DELETE /api/tasks/<id>/` | Change or delete a task |
| `PUT /api/tasks/<id>/done/` | Mark a task as done or not |
| `GET /api/sleep/?from=&to=` | Minutes slept before each day |
| `PUT`, `DELETE /api/sleep/<date>/` | Correct a night by hand, or go back to the calculated time |
| `GET`, `POST /api/books/` | Read all books with their progress or add one |
| `PUT`, `DELETE /api/books/<id>/` | Change or delete a book |
| `PUT`, `DELETE /api/books/<id>/days/<date>/` | Save or remove the page reached on a day |
| `GET`, `POST /api/habits/` | Read all habits with their days and streaks, or add one |
| `PUT`, `DELETE /api/habits/<id>/` | Rename or delete a habit |
| `PUT /api/habits/<id>/days/<date>/` | Mark a habit as done or not on a day |
| `GET`, `PUT /api/reviews/<date>/` | The week of a date in numbers, and what was written about it |
| `GET /api/patterns/` | What goes together with the mood in the last year |
| `GET /api/memories/<date>/` | The same day in earlier years |
| `POST /api/search/` | Find text anywhere |
| `GET`, `PUT /api/everything/` | Export everything, or replace everything with an export |
| `GET`, `PUT /api/assistant/` | Pixel's messages and settings |
| `POST /api/assistant/dismiss/` | Dismiss a message |
| `GET /api/assistant/comment/?action=&id=&date=` | What Pixel says about a change |
| `GET`, `POST /api/agents/` | Connected agents and their latest changes; create a token |
| `DELETE /api/agents/<id>/` | Disconnect an agent |
| `GET`, `POST /api/oauth/approval/` | What an agent asks for; allow or refuse it |
| `POST /api/oauth/register/`, `token/`, `revoke/` | How agents register and get tokens |
| `POST /api/mcp/` | The MCP server. Needs an agent's token |

## Credits

Inspired by [Mood Pixels by TaiOne](https://github.com/peterkuo/mood-pixels), which this project began as a rewrite of. Released under the [MIT License](LICENSE).
