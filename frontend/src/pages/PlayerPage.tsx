import { Alert, Anchor, Badge, Group, Loader, Paper, Select, Stack, Table, Text, Title } from '@mantine/core'
import { useMemo, useState } from 'react'
import { Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, type GameLogRow, type StatLine } from '../api'
import { useDataStatus } from '../dataStatus'
import { fmtDate, fmtPct, fmtStat } from '../format'
import { links } from '../router'
import { useApi } from '../useApi'

const SUMMARY_COLUMNS: [keyof StatLine, string, 'gp' | 'stat' | 'pct'][] = [
  ['gp', 'GP', 'gp'],
  ['min', 'MIN', 'stat'],
  ['pts', 'PTS', 'stat'],
  ['reb', 'REB', 'stat'],
  ['ast', 'AST', 'stat'],
  ['stl', 'STL', 'stat'],
  ['blk', 'BLK', 'stat'],
  ['fg3m', '3PM', 'stat'],
  ['fg_pct', 'FG%', 'pct'],
  ['fga', 'FGA', 'stat'],
  ['ft_pct', 'FT%', 'pct'],
  ['fta', 'FTA', 'stat'],
  ['tov', 'TO', 'stat'],
]

// Stats the trend chart can show. Percentages use makes / attempts.
type TrendKey = 'pts' | 'reb' | 'ast' | 'stl' | 'blk' | 'fg3m' | 'tov' | 'min' | 'fg_pct' | 'ft_pct'
const TREND_OPTIONS: { value: TrendKey; label: string }[] = [
  { value: 'pts', label: 'Points' },
  { value: 'reb', label: 'Rebounds' },
  { value: 'ast', label: 'Assists' },
  { value: 'stl', label: 'Steals' },
  { value: 'blk', label: 'Blocks' },
  { value: 'fg3m', label: 'Three-pointers made' },
  { value: 'tov', label: 'Turnovers' },
  { value: 'min', label: 'Minutes' },
  { value: 'fg_pct', label: 'FG%' },
  { value: 'ft_pct', label: 'FT%' },
]
const ROLLING = 5

function gameValue(g: GameLogRow, key: TrendKey): [number, number] {
  // Returns [numerator, denominator] so percentages roll up correctly.
  if (key === 'fg_pct') return [g.fgm, g.fga]
  if (key === 'ft_pct') return [g.ftm, g.fta]
  return [g[key], 1]
}

function trendData(games: GameLogRow[], key: TrendKey) {
  const ordered = [...games].reverse() // oldest first
  return ordered.map((g, i) => {
    const [num, den] = gameValue(g, key)
    const recent = ordered.slice(Math.max(0, i - ROLLING + 1), i + 1).map((x) => gameValue(x, key))
    const sumNum = recent.reduce((s, [n]) => s + n, 0)
    const sumDen = recent.reduce((s, [, d]) => s + d, 0)
    return {
      date: fmtDate(g.game_date),
      opponent: `${g.is_home ? 'vs' : '@'} ${g.opponent_abbr}`,
      value: den ? num / den : null,
      rolling: sumDen ? sumNum / sumDen : null,
    }
  })
}

function Trend({ games }: { games: GameLogRow[] }) {
  const [key, setKey] = useState<TrendKey>('pts')
  const data = useMemo(() => trendData(games, key), [games, key])
  const isPct = key === 'fg_pct' || key === 'ft_pct'
  const fmt = (v: unknown) => (typeof v === 'number' ? (isPct ? fmtPct(v) : v.toFixed(1)) : '–')

  return (
    <Paper withBorder p="md">
      <Group justify="space-between" mb="sm">
        <Title order={4}>Trend</Title>
        <Select data={TREND_OPTIONS} value={key} onChange={(v) => v && setKey(v as TrendKey)} allowDeselect={false} w={220} />
      </Group>
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={data} margin={{ top: 5, right: 10, bottom: 5, left: -10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--mantine-color-default-border)" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={12} />
          <YAxis tick={{ fontSize: 12 }} tickFormatter={fmt} domain={isPct ? [0, 1] : [0, 'auto']} />
          <Tooltip
            formatter={(v, name) => [fmt(v), name]}
            labelFormatter={(label, items) => `${label} ${items?.[0]?.payload?.opponent ?? ''}`}
            contentStyle={{ background: 'var(--mantine-color-body)', borderColor: 'var(--mantine-color-default-border)' }}
          />
          <Legend />
          <Bar dataKey="value" name="Game" fill="var(--mantine-color-blue-3)" />
          <Line dataKey="rolling" name={`${ROLLING}-game average`} stroke="var(--mantine-color-orange-6)" strokeWidth={2} dot={false} connectNulls />
        </ComposedChart>
      </ResponsiveContainer>
      {isPct && (
        <Text size="xs" c="dimmed">
          Games with no attempts have no bar. The average uses total makes ÷ total attempts over the last {ROLLING} games.
        </Text>
      )}
    </Paper>
  )
}

export function PlayerPage({ id }: { id: number }) {
  const { status } = useDataStatus()
  const { data, error, loading } = useApi(() => api.player(id), [id, status?.data_version ?? 0])

  if (error) {
    return (
      <Stack>
        <Anchor href={links.players}>← All players</Anchor>
        <Alert color="red" title="Couldn't load this player">
          {error}
        </Alert>
      </Stack>
    )
  }
  if (!data) return loading ? <Loader /> : null

  const { player, windows, game_log } = data
  return (
    <Stack gap="md">
      <Anchor href={links.players}>← All players</Anchor>
      <Group gap="sm" align="center">
        <Title order={2}>{player.name}</Title>
        <Badge variant="light">{player.team ?? 'Free agent'}</Badge>
        {player.position && <Badge variant="outline">{player.position}</Badge>}
        {player.jersey && <Text c="dimmed">#{player.jersey}</Text>}
      </Group>

      <Paper withBorder p="md">
        <Title order={4} mb="sm">
          Averages per game
        </Title>
        <Table.ScrollContainer minWidth={800} type="native">
          <Table fz="sm" verticalSpacing={4} style={{ fontVariantNumeric: 'tabular-nums' }}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Window</Table.Th>
                {SUMMARY_COLUMNS.map(([key, label]) => (
                  <Table.Th key={key} ta="right">
                    {label}
                  </Table.Th>
                ))}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {windows.map((w) => (
                <Table.Tr key={w.window}>
                  <Table.Td style={{ whiteSpace: 'nowrap' }}>
                    {w.label}{' '}
                    <Text span size="xs" c="dimmed">
                      {fmtDate(w.start_date)} – {fmtDate(w.end_date)}
                    </Text>
                  </Table.Td>
                  {w.stats ? (
                    SUMMARY_COLUMNS.map(([key, , kind]) => (
                      <Table.Td key={key} ta="right">
                        {kind === 'pct' ? fmtPct(w.stats![key]) : kind === 'gp' ? w.stats![key] : fmtStat(w.stats![key])}
                      </Table.Td>
                    ))
                  ) : (
                    <Table.Td colSpan={SUMMARY_COLUMNS.length} c="dimmed">
                      No games in this window
                    </Table.Td>
                  )}
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Paper>

      <Paper withBorder p="md">
        <Title order={4}>Z-score breakdown</Title>
        <Text c="dimmed" size="sm">
          Coming in phase 2 (z-scores and punt rankings).
        </Text>
      </Paper>

      {game_log.length > 0 && <Trend games={game_log} />}

      <Paper withBorder p="md">
        <Title order={4} mb="sm">
          Game log ({game_log.length} games)
        </Title>
        <Table.ScrollContainer minWidth={900} type="native">
          <Table striped fz="sm" verticalSpacing={4} style={{ fontVariantNumeric: 'tabular-nums' }}>
            <Table.Thead>
              <Table.Tr>
                {['Date', 'Opp', 'W/L', 'MIN', 'PTS', 'REB', 'AST', 'STL', 'BLK', '3PM', 'FG', 'FT', 'TO', '+/-'].map((h, i) => (
                  <Table.Th key={h} ta={i < 3 ? 'left' : 'right'}>
                    {h}
                  </Table.Th>
                ))}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {game_log.map((g) => (
                <Table.Tr key={g.game_id}>
                  <Table.Td>{fmtDate(g.game_date)}</Table.Td>
                  <Table.Td style={{ whiteSpace: 'nowrap' }}>
                    {g.is_home ? 'vs' : '@'} {g.opponent_abbr}
                  </Table.Td>
                  <Table.Td c={g.wl === 'W' ? 'green' : g.wl === 'L' ? 'red' : undefined}>{g.wl ?? '–'}</Table.Td>
                  <Table.Td ta="right">{g.min.toFixed(0)}</Table.Td>
                  <Table.Td ta="right">{g.pts}</Table.Td>
                  <Table.Td ta="right">{g.reb}</Table.Td>
                  <Table.Td ta="right">{g.ast}</Table.Td>
                  <Table.Td ta="right">{g.stl}</Table.Td>
                  <Table.Td ta="right">{g.blk}</Table.Td>
                  <Table.Td ta="right">{g.fg3m}</Table.Td>
                  <Table.Td ta="right">
                    {g.fgm}-{g.fga}
                  </Table.Td>
                  <Table.Td ta="right">
                    {g.ftm}-{g.fta}
                  </Table.Td>
                  <Table.Td ta="right">{g.tov}</Table.Td>
                  <Table.Td ta="right">{g.plus_minus > 0 ? `+${g.plus_minus}` : g.plus_minus}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Paper>
    </Stack>
  )
}
