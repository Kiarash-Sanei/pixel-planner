# Mood Pixels

A calm daily mood tracker with a Year in Pixels heatmap. Everything stays in your browser: no account, no server, no tracking.

**Live:** https://kiarash-sanei.github.io/mood-pixels/

This is a React and Next.js rewrite of [Mood Pixels by TaiOne](https://github.com/peterkuo/mood-pixels), in English only and without sample data.

## Features

- Log one of five moods per day, with up to 5 short tags and a 140-character note
- Year heatmap and month calendar, with mood filters and arrow-key navigation
- Entry count, day streak, average mood and top tag
- JSON backup and restore, compatible with the original app's backups
- Year poster as PNG, containing colors and totals but never notes or tags
- Works offline and can be added to a phone's home screen

## Development

Requires Node.js 20.9 or later.

```sh
npm install
npm run dev
```

`npm run build` writes the static site to `out/`.

## Deployment

`.github/workflows/pages.yml` builds the site and deploys it to GitHub Pages on every push to `main` or `nextjs-rewrite`. The repository's Pages source must be set to "GitHub Actions".

## Data

Entries are stored in `localStorage` under `mood-pixels.entries.v1`, keyed by local date:

```json
{ "app": "mood-pixels", "schema": 1, "entries": { "2026-12-31": { "mood": 4, "tags": ["work"], "note": "Good day" } } }
```

## License

[MIT](LICENSE), © 2026 TaiOne.
