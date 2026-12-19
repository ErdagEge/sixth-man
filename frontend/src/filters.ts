// Player table filters (search, position, team, minimum games and minutes).
import type { Mode, PlayerRow } from './api'
import { normalizeName } from './format'

export interface Filters {
  search: string
  position: string // 'all' | 'G' | 'F' | 'C'
  team: string | null
  minGp: number | string
  minMin: number | string
}

export const NO_FILTERS: Filters = { search: '', position: 'all', team: null, minGp: 0, minMin: 0 }

export function applyFilters(rows: PlayerRow[], f: Filters, mode: Mode): PlayerRow[] {
  const query = normalizeName(f.search.trim())
  const gpFloor = Number(f.minGp) || 0
  const minFloor = Number(f.minMin) || 0
  return rows.filter((r) => {
    if (query && !normalizeName(r.name).includes(query)) return false
    if (f.position !== 'all' && !(r.position ?? '').includes(f.position)) return false
    if (f.team && (r.team ?? 'FA') !== f.team) return false
    if (r.gp < gpFloor) return false
    // The minutes filter is per game, even in the Totals view.
    const mpg = mode === 'totals' ? (r.min ?? 0) / r.gp : (r.min ?? 0)
    return mpg >= minFloor
  })
}
