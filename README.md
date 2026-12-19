# Sixth Man

A personal fantasy basketball tool for one Yahoo H2H 9-cat league. It runs only on this computer.
See [PROJECT_SPEC.md](PROJECT_SPEC.md) for what it does and how it is built.

**Status:** Phase 1 (NBA data + player explorer). The Players page lists every NBA player this season, sortable by
any stat, for the season or the last 30, 14 or 7 days.

## What you need (one-time)

- **Homebrew**: already installed on this Mac.
- **uv**: manages Python. Install with `brew install uv`.
- **Node.js** (version 20 or newer): runs the web page. Check with `node --version`.

You don't need to install Python yourself: uv downloads the right version (3.12) on first start.

## Start the app

From the project folder, run:

```bash
./start.sh
```

The first start takes a minute or two while it installs things. After that:

1. Your browser opens **http://localhost:5173** on the **Players** page.
2. The very first time, a yellow box says there's no data yet: click **Refresh data** (top right).
   It downloads this season's stats from stats.nba.com in a few seconds.

Leave the terminal window open while you use the app. Press **Ctrl+C** in it to stop.

## Using the Players page

- **Season / Last 30 / 14 / 7 days** picks which games count. "Last 7 days" means the 7 calendar days ending on
  the most recent game in the data (shown top right as "Games through …").
- **Per game / Per 36 / Totals** picks how stats are shown. Per 36 = what a player produces per 36 minutes on court.
- Click any **column header** to sort by it (click again to flip the order).
- **Search** ignores accents ("doncic" finds Dončić). **Min games** and **Min minutes/game** hide small samples;
  use them with Per 36, or players with one garbage-time minute top the list.
- FG% and FT% are total makes ÷ total attempts. FGA and FTA show how much each player's percentage counts.
- Click a **player's name** for their game log, a trend chart and averages for each time window.
- Players with no current NBA team show **FA**. Availability in your league (rostered / free agent) comes with the
  Yahoo sync in phase 3.

## Refreshing data

The app only reads its own local database. New stats arrive only when you refresh:

- In the app: the **Refresh data** button (top right). Do it once a day, e.g. in the morning after the night's games.
- Or in a terminal: `cd backend && uv run ingest`

A refresh makes two requests to stats.nba.com, spaced a second apart, with automatic retries. If it fails, the app
shows a red box explaining why and keeps showing the last good data with its date. It never shows half-updated numbers.

## Settings and secrets

On first start, `start.sh` copies `.env.example` to `.env`. That file holds the Yahoo keys (from phase 3) and
the port numbers. `.env` is never committed to git. Don't share it.

## Fixing common problems

| What you see | What to do |
|---|---|
| `uv is not installed` | Run `brew install uv`, then start again. |
| `Port 8000 (or 5173) is already in use` | The app is probably already running in another terminal window. Stop it with Ctrl+C there, or change `BACKEND_PORT` / `FRONTEND_PORT` in `.env`. |
| Red box "Can't reach the backend" | The backend stopped or crashed. Look at the terminal for an error, press Ctrl+C, and run `./start.sh` again. |
| `permission denied: ./start.sh` | Run `chmod +x start.sh` once. |
| Red box "The last refresh failed … after 3 tries" | stats.nba.com was slow, down, or blocking requests. Wait a few minutes and click **Refresh data** again. It only works from a home network, not from cloud servers or some VPNs. |
| Red box "stats.nba.com changed the … data: missing columns" | NBA.com changed their data format. Ask Claude Code to update `backend/app/ingest/nba.py`. |
| Numbers look out of date | Check "Games through …" top right, then click **Refresh data**. |
| Something looks broken after an update | The database is only a local copy: stop the app, delete `data/sixth_man.db`, start again and click **Refresh data**. |

## For the builder

- Backend tests: `cd backend && uv run pytest` (they use a throwaway database and never call stats.nba.com)
- Backend API docs (while running): http://localhost:8000/docs
- Frontend type check and build: `cd frontend && npm run build`

### Layout

```
backend/app/api      FastAPI routes
backend/app/ingest   pull jobs; ALL nba_api calls live in ingest/nba.py
backend/app/data.py  reads the database into DataFrames (cached until the next refresh)
backend/app/models   SQLAlchemy tables
backend/app/engine   pure calculations (z-scores, projections, sim, fit)
backend/tests        tests
frontend/            React + Vite + TypeScript + Mantine
data/                SQLite database and manual ID overrides (git-ignored)
start.sh             starts everything
```
