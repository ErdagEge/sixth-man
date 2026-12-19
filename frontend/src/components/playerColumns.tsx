// Column definitions for the player tables.
import { Anchor, Badge, Text } from '@mantine/core'
import type { ReactNode } from 'react'
import { CATEGORIES, type Category, type Mode, type PlayerRow } from '../api'
import { fmtPct, fmtStat, fmtZ, zBackground } from '../format'
import { links } from '../router'
import type { Col } from './tableSetup'


export const playerColumns: Col[] = [
  {
    accessorKey: 'name',
    header: 'Player',
    sortFn: 'text',
    cell: ({ row }) => (
      <Anchor href={links.player(row.original.player_id)} fw={500} style={{ whiteSpace: 'nowrap' }}>
        {row.original.name}
      </Anchor>
    ),
  },
  {
    accessorKey: 'team',
    header: 'Team',
    sortFn: 'text',
    sortUndefined: 'last',
    cell: ({ getValue }) =>
      (getValue() as string | null) ?? (
        <Badge size="xs" variant="outline" color="gray">
          FA
        </Badge>
      ),
  },
  {
    accessorKey: 'position',
    header: 'Pos',
    sortFn: 'text',
    sortUndefined: 'last',
    cell: ({ getValue }) => (getValue() as string | null) ?? '–',
  },
]

function numberColumn(
  key: keyof PlayerRow,
  header: string,
  tooltip: string,
  render: (value: number | null | undefined) => ReactNode,
  extra: Partial<Col> = {},
): Col {
  return {
    id: key,
    accessorFn: (row) => (row[key] as number | null | undefined) ?? undefined,
    header,
    sortFn: 'basic',
    sortDescFirst: true,
    sortUndefined: 'last',
    cell: ({ row }) => render(row.original[key] as number | null | undefined),
    meta: { numeric: true, tooltip },
    ...extra,
  } as Col
}

export const gpColumn = numberColumn('gp', 'GP', 'Games played', (v) => v ?? '–')

export function minutesColumn(mode: Mode): Col {
  return numberColumn('min', 'MIN', 'Minutes (per game, or total in Totals view)', (v) => fmtStat(v, mode))
}

const STATS: [keyof PlayerRow, string, string, 'stat' | 'pct'][] = [
  ['pts', 'PTS', 'Points', 'stat'],
  ['reb', 'REB', 'Rebounds', 'stat'],
  ['ast', 'AST', 'Assists', 'stat'],
  ['stl', 'STL', 'Steals', 'stat'],
  ['blk', 'BLK', 'Blocks', 'stat'],
  ['fg3m', '3PM', 'Three-pointers made', 'stat'],
  ['fg_pct', 'FG%', 'Field goal % (total makes ÷ total attempts)', 'pct'],
  ['fga', 'FGA', 'Field goal attempts: how much FG% counts', 'stat'],
  ['ft_pct', 'FT%', 'Free throw % (total makes ÷ total attempts)', 'pct'],
  ['fta', 'FTA', 'Free throw attempts: how much FT% counts', 'stat'],
  ['tov', 'TO', 'Turnovers (fewer is better)', 'stat'],
]

export function statColumns(mode: Mode): Col[] {
  return STATS.map(([key, header, tooltip, kind]) =>
    numberColumn(key, header, tooltip, (v) => (kind === 'pct' ? fmtPct(v) : fmtStat(v, mode))),
  )
}

const Z_TOOLTIPS: Record<Category, string> = {
  pts: 'Points z-score',
  reb: 'Rebounds z-score',
  ast: 'Assists z-score',
  stl: 'Steals z-score',
  blk: 'Blocks z-score',
  fg3m: 'Three-pointers made z-score',
  fg_pct: 'FG% z-score, by volume impact: (FG% − pool FG%) × attempts',
  ft_pct: 'FT% z-score, by volume impact: (FT% − pool FT%) × attempts',
  tov: 'Turnovers z-score (fewer turnovers = higher score)',
}

/** One column per category; punted ones are greyed out and uncoloured. */
export function zColumns(punted: Category[]): Col[] {
  return CATEGORIES.map(({ key, label }) => {
    const isPunted = punted.includes(key)
    const zKey = `z_${key}` as keyof PlayerRow
    const tooltip = isPunted ? `${Z_TOOLTIPS[key]}. Punted: not counted in the total.` : Z_TOOLTIPS[key]
    return numberColumn(zKey, label, tooltip, (v) => fmtZ(v, 1), {
      meta: {
        numeric: true,
        tooltip,
        muted: isPunted,
        cellStyle: isPunted ? undefined : (row) => ({ background: zBackground(row[zKey] as number | undefined) }),
      },
    })
  })
}

export function totalColumn(punted: Category[]): Col {
  const tip = punted.length
    ? `Sum of z-scores without ${CATEGORIES.filter((c) => punted.includes(c.key)).map((c) => c.label).join(', ')}`
    : 'Sum of all 9 z-scores'
  return numberColumn('z_total', 'Total', tip, (v) => <b>{fmtZ(v)}</b>)
}

export const rankColumn: Col = numberColumn('rank', 'Rank', 'Rank by total z-score (with your punts)', (v) => v ?? '–', {
  sortDescFirst: false,
})

export const rankChangeColumn: Col = numberColumn(
  'rank_change',
  '±',
  'Places gained (▲) or lost (▼) compared with no punts',
  (v) =>
    !v ? (
      <Text span c="dimmed">
        –
      </Text>
    ) : (
      <Text span c={v > 0 ? 'green' : 'red'} fw={600} style={{ whiteSpace: 'nowrap' }}>
        {v > 0 ? '▲' : '▼'}
        {Math.abs(v)}
      </Text>
    ),
)

