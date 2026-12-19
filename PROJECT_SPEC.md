# Fantasy NBA Tool — Project Spec

A personal web app for one Yahoo fantasy basketball league. It shows player stats, ranks players for a punt build, and projects players, rosters and weekly matchups.

**Owner:** Ege, who manages the project and reviews it in the browser. **Builder:** Claude Code, which writes all the code.

---

## 1. Locked decisions

| Topic | Decision |
|---|---|
| League format | H2H, 9-cat: PTS, REB, AST, STL, BLK, 3PM, FG%, FT%, TO |
| League size | 14 teams |
| Lineups | Set daily |
| Platform | Yahoo Fantasy, read-only through the official API |
| Punts | Set by hand in the app; no auto-detection |
| Projections | Our own model, built on free NBA data only |
| App type | A full web app run locally: FastAPI backend + React frontend |
| Users | One (Ege). Personal use, never hosted publicly |

---

## 2. Scope

### In scope (v1)
1. **Player explorer**: a searchable, sortable table of every NBA player.
   - Views: per-game, per-36, totals; date windows: season, last 7, 14 and 30 days
   - A 9-cat z-score for each category, plus a total
   - Filters: position, NBA team, availability (rostered or free agent in my league)
   - A player detail page with game log, trend charts and z-score breakdown
2. **Punt rankings**: z-score rankings that recompute when categories are punted.
   - A punt settings panel with a checkbox for each category, saved
3. **Yahoo sync**: league settings, all 14 rosters, matchups/schedule, free agents and position eligibility.
4. **Projections**
   - Rest-of-season (ROS) projection for each player and category
   - Weekly projection for my team and my opponent, accounting for daily lineups (see 5.5)
   - A win probability for each category in the current H2H matchup
5. **Fit score**: how much a player helps *my* team given my punts and where I stand.
   - Two modes: **ROS fit** (long-term pickups and drops) and **This-week fit** (streaming against my current opponent)
   - A free-agent recommendation list sorted by fit, with a "who to drop" suggestion from my roster

### Out of scope (v1)
Trade analyzer (planned for v2, reusing fit scores), injury and news feeds, DFS, betting, multiple leagues, other platforms, mobile app, public hosting, writing anything back to Yahoo (no automatic adds or lineup changes).

---

## 3. Data sources and boundaries

| Data | Source | Notes |
|---|---|---|
| NBA stats, game logs, schedule | `nba_api` (Python, wraps stats.nba.com) | Unofficial and free; NBA.com Terms of Use apply. Endpoints are undocumented and can change. |
| League, rosters, matchups, free agents | Yahoo Fantasy Sports API (OAuth 2.0) | Official. Read-only is enough. Needs a Yahoo Developer app and possibly the signed API Access and Use Agreement. |
| Projections | Calculated in this app | No paid data and no scraping of projection sites. |

**Rules**
- **Cache everything locally.** The app reads from its own database. Network calls happen only during an ingest/refresh.
- **Be polite to stats.nba.com:** throttle requests (about 1 per second), use retries with backoff, and never call it from a page load.
- **Run on the local machine only.** stats.nba.com commonly blocks cloud and datacenter IPs.
- **Secrets** (Yahoo client ID/secret, tokens) live in `.env`, which is git-ignored. Never commit them.
- **Player ID mapping:** Yahoo and NBA.com use different player IDs. Keep a `player_map` table, matched on name + team + position, with a manual override file for misses. Unmatched players are logged, not silently dropped.
- **Yahoo OAuth redirect URI:** check Yahoo's current requirements (they may require HTTPS) before building the login flow.

---

## 4. Architecture

```
fantasy-nba/
  backend/
    app/
      api/          # FastAPI routes
      ingest/       # nba_api + Yahoo pull jobs
      models/       # SQLAlchemy tables
      engine/       # z-scores, projections, matchup sim, fit score (pure functions)
    tests/
  frontend/         # React + Vite + TypeScript
  data/             # SQLite file, manual ID overrides
  .env.example
  README.md         # plain-language run instructions
```

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, SQLite, pandas. Use `uv` for dependencies.
- **Frontend:** React + Vite + TypeScript, an off-the-shelf component library (Mantine or shadcn/ui), TanStack Table for the large stat tables, Recharts for charts.
- **Refresh:** a CLI command (`ingest`) plus a "Refresh data" button in the app. A nightly scheduled run is optional.
- **One-command start:** a single script starts the backend and frontend together.
- **Engine code is pure:** functions that take DataFrames in and return DataFrames, with no I/O, so they are easy to test.

### Core tables (starting point)
`players`, `player_map`, `nba_games`, `player_game_logs`, `nba_schedule`, `league_settings`, `fantasy_teams`, `rosters` (keyed by date), `matchups`, `punt_settings`, `projections` (with a model version), `ingest_runs` (a log).

---

## 5. Core calculations

### 5.1 Z-scores
- **Player pool:** the top N players, where N = 14 × roster size from Yahoo settings. Compute the mean and standard deviation from that pool, recalculating once after the first pass.
- **Counting categories:** z = (player − pool mean) / pool std. **TO is inverted** (fewer is better).
- **FG% and FT% use volume impact:** (player% − pool average%) × attempts, then z-score that value. This stops low-volume shooters from looking elite.
- Available for every date window and as per-game or totals.

### 5.2 Punt rankings
- Total = sum of z-scores over the categories that aren't punted.
- Show the rank change compared with an unpunted ranking (the players who rise are the punt targets).

### 5.3 ROS projection (v1 model, kept simple)
- Project **minutes** and **per-minute rates** separately, then multiply them.
- Per-minute rates: a weighted blend of the current season, the last 15 games and the prior season, pulled toward the prior season when the sample is small.
- Minutes: a blend of the last 10 games and the season, weighted toward recent games.
- FG% and FT%: project makes and attempts, never the percentage directly.
- **Manual flags:** OUT until a date, or a minutes override, for injuries and role changes.
- **Backtest:** a script that projects from a past date and compares against what happened (mean absolute error by category). Show the result in the app so model changes can be judged.

### 5.4 Fit score
- Each non-punted category gets a weight from how contested it is: `w = 4·p·(1−p)`, where p is my win probability in that category. A 50/50 category gets weight 1; a sure win or sure loss gets about 0. Punted categories get 0.
- **ROS fit:** p is measured against a league-average team.
- **This-week fit:** p is measured against my current opponent, and the player's value counts only the games he would actually start this week (see 5.5).
- Fit = Σ w_c × z_c(player). The drop suggestion is the roster player with the lowest fit.

### 5.5 Weekly projection with daily lineups
- For each remaining day of the matchup: list my players who have a game, fill Yahoo's active slots (PG, SG, G, SF, PF, F, C, UTIL as given in the league settings) by position eligibility, and pick the highest-value players when more have games than there are slots.
- The team's weekly projection = the sum of projected stats from the players who start.
- **Win probability:** Monte Carlo simulation (for example 10,000 runs) of both teams' weekly totals, using game-to-game variance from game logs. Report a win probability for each category and the expected category score (for example 5.2–3.8).
- Bonus in v1 if cheap: a "today's start/sit" view using the same slot-filling logic.

---

## 6. Build phases

Each phase ends with something visible to check in the browser. Don't start the next phase until the current one is checked.

| # | Phase | Done when |
|---|---|---|
| 0 | Setup: repo, backend + frontend skeleton, one-command start, README | Running one command opens an app page that says "hello" |
| 1 | NBA data ingest + player explorer | I can sort every player by any stat and switch between season and last 7/14/30 days |
| 2 | Z-scores + punt rankings | Punting FT% moves high-volume bad free-throw shooters up the rankings |
| 3 | Yahoo sync + ID mapping | My roster and my opponent's roster appear correctly; the unmatched-player list is empty or explained |
| 4 | Projections + weekly matchup simulation | This week's matchup page shows a win probability for each category; the backtest page shows the error figures |
| 5 | Fit score + free-agent recommendations | Free agents are sorted by fit for ROS and for this week, with a drop suggestion |

---

## 7. How Claude Code should work on this

The owner is not a developer and will manage the project rather than review code.
- Work **one phase at a time**. Start each phase with a short plain-language plan.
- End each phase with: what was built, **how to check it in the browser** (exact steps), and any known gaps.
- Write tests for all engine code (z-scores, projections, fit, slot filling) using small, hand-checkable examples.
- Keep `README.md` current with plain-language instructions to start, refresh data and fix common problems.
- Ask before adding a new data source, paid service or major dependency, or before changing anything in section 1.
- When a data source breaks (nba_api endpoint changes, Yahoo token expiry), fail with a clear message in the app rather than showing wrong numbers.

---

## 8. Risks to watch
- **nba_api endpoint changes:** keep all nba_api calls in one module so fixes stay in one place.
- **Yahoo API access approval:** apply on day one; phases 1–2 don't need it.
- **Yahoo ↔ NBA player matching:** names with accents, suffixes (Jr., III) and mid-season trades.
- **Projection quality:** the backtest is what keeps the model honest; don't tune it by feel.
