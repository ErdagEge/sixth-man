// Typed calls to the FastAPI backend (proxied at /api by Vite).

export type StatWindow = 'season' | '30' | '14' | '7'
export type Mode = 'per_game' | 'per_36' | 'totals'

export interface StatLine {
  gp: number
  min: number | null
  pts: number | null
  reb: number | null
  ast: number | null
  stl: number | null
  blk: number | null
  fg3m: number | null
  fgm: number | null
  fga: number | null
  fg_pct: number | null
  ftm: number | null
  fta: number | null
  ft_pct: number | null
  tov: number | null
}

export interface PlayerRow extends StatLine {
  player_id: number
  name: string
  team: string | null
  position: string | null
}

export interface PlayersResponse {
  season: string
  window: StatWindow
  window_label: string
  mode: Mode
  start_date: string | null
  end_date: string | null
  rows: PlayerRow[]
}

export interface RunInfo {
  id: number
  status: 'running' | 'success' | 'failed'
  season: string
  started_at: string
  finished_at: string | null
  players_count: number | null
  game_logs_count: number | null
  data_through: string | null
  message: string | null
}

export interface StatusResponse {
  season: string
  has_data: boolean
  data_through: string | null
  data_version: number
  refreshing: boolean
  last_run: RunInfo | null
  last_success: RunInfo | null
}

export interface GameLogRow {
  game_id: string
  game_date: string
  team_abbr: string
  opponent_abbr: string
  is_home: boolean
  wl: 'W' | 'L' | null
  min: number
  pts: number
  reb: number
  ast: number
  stl: number
  blk: number
  fg3m: number
  fgm: number
  fga: number
  ftm: number
  fta: number
  tov: number
  plus_minus: number
}

export interface PlayerDetail {
  season: string
  as_of: string | null
  player: { player_id: number; name: string; team: string | null; position: string | null; jersey: string | null }
  windows: { window: StatWindow; label: string; start_date: string | null; end_date: string | null; stats: StatLine | null }[]
  game_log: GameLogRow[]
}

export class ApiError extends Error {}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new ApiError("Can't reach the backend. Is it running? Start everything with ./start.sh")
  }
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (typeof body?.detail === 'string') detail = body.detail
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  status: () => request<StatusResponse>('/api/status'),
  refresh: () => request<{ started: boolean }>('/api/refresh', { method: 'POST' }),
  players: (window: StatWindow, mode: Mode) =>
    request<PlayersResponse>(`/api/players?window=${window}&mode=${mode}`),
  player: (id: number) => request<PlayerDetail>(`/api/players/${id}`),
}
