# Mood Pixels

A calm, 100% local daily mood tracker and Year in Pixels heatmap for iPhone, iPad, Android phones and tablets, and desktop browsers.

Tap one of five muted mood colors in three seconds, add optional short tags or a one-line note, and watch your year unfold — with no account, no cloud sync, no ads, and zero external dependencies.

- **Status**: `v001 · Beta` (verified locally; pending single-line GitHub repository creation and Pages deployment)
- **Planned URL**: `https://peterkuo.github.io/mood-pixels/`

## Highlights

- **3-second daily log**: Five tactile botanical mood colors with clean line SVG marks (no emojis), optional short tags (8 presets + custom, up to 5 per day), and an optional one-line note (up to 140 characters).
- **Year in Pixels & Month view**: Classic 12 × 31 Year-in-Pixels heatmap with keyboard arrow navigation and leap-year accuracy, plus a comfortable Month calendar view for one-handed mobile tapping.
- **Filter & calm insights**: Tap any mood pill in the legend to highlight matching days. Tracks logged count, current day streak, average mood, top tag, and proportional distribution bar.
- **Ready to explore on first open**: Loads clearly labeled sample entries (`demo: true`) on a fresh browser so you can try everything immediately, with one-tap **Start fresh** and Undo.
- **100% local privacy & JSON backup**: Entries are stored strictly in browser `localStorage`. Export or import portable JSON backups anytime (merged by date with Undo). Export a privacy-safe **Year PNG** poster containing only colors and summary stats (never private notes or tags).
- **Offline single-file & PWA**: Download a standalone fixed-version HTML file (Ctrl+S, ⌘S, or **? → Download offline HTML**) or add it to your iPhone/iPad/Android Home Screen.

## Languages (Beta)

Full **English** and **Traditional Chinese (`zh-TW`)** UI translations are included in `v001 · Beta`. The shared Help/install shell covers all 18 languages, while app-specific labels in the other 16 languages temporarily fall back to English until general release.

Automatic mode uses the browser’s primary language (`navigator.languages[0]`), falling back to English if unsupported.

## Page views

On the official GitHub Pages site, [GoatCounter](https://www.goatcounter.com/help/privacy) counts online page visits under the fixed path `/mood-pixels/`. The request uses a fixed title and random cache buster, excluding URL parameters, fragments, moods, tags, and notes. Local previews, offline launches, and downloaded HTML files never send counts.

## Updates and offline use

- **Browser tabs** check for a newer release each time you open or reload online.
- **Installed Home Screen apps** keep a separate cached copy and update only when you tap **? → Check for updates and install** (never forcibly reloading while you have an unsaved note draft).
- **Offline HTML downloads** stay permanently on the downloaded version even when online; download again to get a newer release.

## Development

Requires Node.js 22.15+ (or 24+) and Git. Run from the project root:

```sh
node tools/icons.mjs
node tools/prepare-preview.mjs
node --test tools/verify.mjs
node tools/preview.mjs
```

Open [the local preview](http://127.0.0.1:4173/).

Before removing the `Beta` label for general release, complete all 18 app-specific UI translations and pass the 5-persona black-box QA checklist documented in `webapp-kit/docs/PERSONA-QA.md`.

## Author and license

I write under the pen name TaiOne, which sounds like Taiwan. If these little tools make your day a bit easier, I hope they’ll bring Taiwan a little closer to your heart.

[MIT License](LICENSE) · [Handoff](docs/HANDOFF.md)
