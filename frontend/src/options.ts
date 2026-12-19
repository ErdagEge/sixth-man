import type { StatWindow } from './api'

export const WINDOWS: { value: StatWindow; label: string }[] = [
  { value: 'season', label: 'Season' },
  { value: '30', label: 'Last 30 days' },
  { value: '14', label: 'Last 14 days' },
  { value: '7', label: 'Last 7 days' },
]
