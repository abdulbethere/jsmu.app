# jsmu.app

Exam practice site for JSMU first-year MBBS students: MCQ bank with past papers, mock exams, OSPE stations, flashcards, notes, syllabus tracker, trends, analytics, leaderboard, Battle Mode and Study Rooms.

Private record of the source. Not affiliated with Jinnah Sindh Medical University.

## Layout

| Path | What it is |
|---|---|
| `index.html` | The whole web app (single page) |
| `data/` | Question bank (`mcqs.js`), mock exam pool (`mock.js`), notes, clinical flashcards |
| `img/` | OSPE and notes images |
| `brand/`, `logo/` | Icons and logo |
| `fb/` | Firebase setup: `config.js`, `firebase-adapter.js`, `firestore.rules`, `make_deploy.py`, tests |
| `battle/` | Cloudflare Worker `jsmu-battle`: Battle Mode (`src/worker.js`) and Study Rooms (`src/study.js`) |

## Deploying the site (Cloudflare Pages)

1. `python3 fb/make_deploy.py` builds `deploy/` (adds version hashes, writes `data/battle-bank.json`). The script uses absolute paths under `/home/claude`; change them if you build elsewhere.
2. Zip the contents of `deploy/` and upload to the Pages project `jsmu-app`.
3. Firestore rules live in `fb/firestore.rules`; publish them in the Firebase console before deploying code that needs them.

## Battle Mode and Study Rooms server

Cloudflare Worker `jsmu-battle` (wss://jsmu-battle.abdulbethere.workers.dev) with SQLite Durable Objects Hub, Room (Battle Mode) and SHub, SRoom (Study Rooms). See `battle/wrangler.toml`.

- Local: `cd battle && npm install && cp .dev.vars.example .dev.vars && npx wrangler dev --port 8799`
- Deploy: `npx wrangler deploy` (or upload through the Cloudflare API).
- The worker reads the question bank from `https://jsmu.app/data/battle-bank.json`, so new questions reach battles after a site deploy.

## Rules for updates

Question ids are permanent, progress data changes are additive only, never save before a successful load. Full rules are kept in the JSMU.APP Claude project docs.
