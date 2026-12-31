# Mood Pixels

A private daily mood tracker that turns your year into a grid of colors. Pick one of five moods each day and watch the pattern build up.

**[Open the app](https://kiarash-sanei.github.io/mood-pixels/)**

Everything you enter stays in your browser. There is no account, server or tracking.

## Features

### Log a day

- Five moods, from Rough to Great, saved with one click
- Up to 5 tags per day, from 8 presets or your own
- An optional note of up to 140 characters
- Edit or remove any past day

### See your year

- Year view: a 12 × 31 grid colored by mood
- Month view: a larger calendar that marks days with tags or a note
- Mood filter and arrow-key navigation
- Days logged, day streak, average mood, top tag and mood mix

### Keep your data

- Export and import JSON backups; imports merge by date
- Save the year as a PNG, which never includes notes or tags
- Undo for 9 seconds after removing, importing or clearing entries
- Works offline after the first visit, and can be added to a phone's home screen

> Entries live only in the browser you used. Clearing its site data deletes them, so export a backup now and then.

## Development

Built with Next.js, React and TypeScript. Requires Node.js 20.9 or later.

```sh
npm install
npm run dev
```

Then open http://localhost:3000.

| Command | What it does |
|---|---|
| `npm run dev` | Starts the development server |
| `npm run build` | Type-checks and writes the static site to `out/` |
| `npm run typecheck` | Type-checks only |

| Path | Contents |
|---|---|
| `app/` | Page, metadata and styles |
| `components/` | Logger, calendars, stats and help window |
| `lib/` | Dates, entry validation, storage and exports |
| `public/` | Icons, web app manifest and offline service worker |

### Data format

Entries are stored in `localStorage` under `mood-pixels.entries.v1`, keyed by local date:

```json
{
  "app": "mood-pixels",
  "schema": 1,
  "entries": {
    "2026-12-31": { "mood": 4, "tags": ["work"], "note": "Good day" }
  }
}
```

Backups use the same format, and backups from the original app can be imported.

## Deployment

Pushing to `main` or `nextjs-rewrite` builds the site and deploys it to GitHub Pages through [`pages.yml`](.github/workflows/pages.yml). In a fork, first set the Pages source to **GitHub Actions** in the repository settings.

## Credits

A React and Next.js rewrite of [Mood Pixels by TaiOne](https://github.com/peterkuo/mood-pixels), released under the [MIT License](LICENSE).
