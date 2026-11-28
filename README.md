# Saving Mr. Saymaz

A match-3 English practice game for Turkish students in grades 5–8. Match gems, answer English
word, block and sentence cards, and rescue Mr. Saymaz from the flood, the lava, the snake or the
dragon. Wins add Ulti points to the student's house in Mr. Saymaz's English League.

## What's in the repository

| Path | What it is |
|---|---|
| `index.html` | The whole game: markup, styles and code (three.js r128 for the 3D room). |
| `words.json`, `stage2.json`, `stage3.json` | The vocabulary bank: Stage 1 words, Stage 2 sentence blocks, Stage 3 sentences, for every grade and unit. |
| `pictures.json`, `emoji/` | Picture tiles (Fluent Emoji, MIT). |
| `saymaz/` | Mr. Saymaz's portraits for the coach and cards. |
| `audio/` | Sampled sound effects and music stems (credits in `audio/CREDITS.txt`). |
| `audio-src/` | The Python scripts that render the audio (FluidR3 GM SoundFont via FluidSynth). |
| `vendor/` | three.js r128 and its post-processing passes, so the game works offline. |
| `icons/` | Home-screen and app icons. |
| `config.js` | The English League address. Set `ultiApi: ''` for a practice-only copy. |
| `scripts/` | The build (`build.mjs`) and the drag-and-drop zip (`package.mjs`). |
| `docs/` | How Ulti points and parts work (`ENGLISH-LEAGUE.md`) and design mock-ups. |
| `thumb.png` | Gallery picture for the claude.ai artifact copy. |

## Build and play locally

Needs Node 18 or newer (and Python 3 for `npm run serve`).

```bash
npm run serve
```

Then open http://localhost:8080. The build writes `dist/`: the game page, a web app manifest and a
service worker, so students can add it to their home screen and play offline.

## Deploy on Vercel

- **From Git:** import this repository in Vercel. `vercel.json` runs `node scripts/build.mjs` and
  publishes `dist/` with the right cache headers. Every push to the production branch redeploys.
- **Drag and drop:** run `npm run package`, unzip `release/saving-mr-saymaz-vercel.zip` into an empty
  folder and drag that folder onto Vercel's new-project page.

Phones pick up a new version on their next visit while online; the offline cache is versioned from
the files' contents.
