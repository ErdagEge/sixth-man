import type { Mode } from './api'

const DASH = '–'

/** Counting stats: one decimal for averages, whole numbers for totals. */
export function fmtStat(value: number | null | undefined, mode: Mode = 'per_game'): string {
  if (value == null || Number.isNaN(value)) return DASH
  return mode === 'totals' ? Math.round(value).toLocaleString() : value.toFixed(1)
}

/** Shooting percentages the basketball way: 0.4763 -> ".476", 1 -> "1.000". */
export function fmtPct(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return DASH
  const text = value.toFixed(3)
  return text.startsWith('0') ? text.slice(1) : text
}

/** "2026-12-18" -> "Dec 18" (or "Dec 18, 2026" with the year). */
export function fmtDate(iso: string | null | undefined, withYear = false): string {
  if (!iso) return DASH
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    ...(withYear ? { year: 'numeric' } : {}),
  })
}

/** "5 minutes ago" style text for a UTC timestamp. */
export function fmtAgo(isoUtc: string | null | undefined): string {
  if (!isoUtc) return DASH
  const seconds = Math.round((Date.now() - new Date(isoUtc).getTime()) / 1000)
  if (seconds < 60) return 'just now'
  const units: [number, Intl.RelativeTimeFormatUnit][] = [
    [60 * 60 * 24, 'day'],
    [60 * 60, 'hour'],
    [60, 'minute'],
  ]
  const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: 'auto' })
  for (const [size, unit] of units) {
    if (seconds >= size) return rtf.format(-Math.floor(seconds / size), unit)
  }
  return 'just now'
}

/** Lowercase and strip accents so "doncic" finds "Dončić". */
export function normalizeName(text: string): string {
  return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
}

/** Signed z-score: +1.23 / −0.45 (true minus sign). */
export function fmtZ(value: number | null | undefined, digits = 2): string {
  if (value == null || Number.isNaN(value)) return DASH
  const text = Math.abs(value).toFixed(digits)
  if (Number(text) === 0) return (0).toFixed(digits)
  return `${value > 0 ? '+' : '−'}${text}`
}

/** Cell background for a z-score: green above average, red below, stronger further out. */
export function zBackground(value: number | null | undefined): string | undefined {
  if (value == null || Number.isNaN(value) || Math.abs(value) < 0.25) return undefined
  const strength = Math.round(Math.min(Math.abs(value) / 3, 1) * 45)
  const color = value > 0 ? 'var(--mantine-color-green-6)' : 'var(--mantine-color-red-6)'
  return `color-mix(in srgb, ${color} ${strength}%, transparent)`
}
