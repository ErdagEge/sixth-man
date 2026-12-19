# Sixth Man

A personal fantasy basketball tool for one Yahoo H2H 9-cat league. It runs only on this computer.
See [PROJECT_SPEC.md](PROJECT_SPEC.md) for what it does and how it is built.

**Status:** Phase 0 (setup). The app starts and shows a "Hello" page; no data yet.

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

1. Your browser opens **http://localhost:5173**.
2. The page says **Hello** with a green "Backend connected" box.

Leave the terminal window open while you use the app. Press **Ctrl+C** in it to stop.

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

## For the builder

- Backend tests: `cd backend && uv run pytest`
- Backend API docs (while running): http://localhost:8000/docs
- Frontend type check and build: `cd frontend && npm run build`

### Layout

```
backend/app/api      FastAPI routes
backend/app/ingest   nba_api + Yahoo pull jobs
backend/app/models   SQLAlchemy tables
backend/app/engine   pure calculations (z-scores, projections, sim, fit)
backend/tests        tests
frontend/            React + Vite + TypeScript + Mantine
data/                SQLite database and manual ID overrides (git-ignored)
start.sh             starts everything
```
