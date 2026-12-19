import {
  Anchor,
  Badge,
  Group,
  Loader,
  NumberInput,
  Paper,
  SegmentedControl,
  Select,
  Stack,
  Table,
  Text,
  TextInput,
  Tooltip,
  UnstyledButton,
} from '@mantine/core'
import { useLocalStorage } from '@mantine/hooks'
import {
  createSortedRowModel,
  flexRender,
  rowSortingFeature,
  sortFn_basic,
  sortFn_text,
  tableFeatures,
  useTable,
  type ColumnDef,
} from '@tanstack/react-table'
import { useMemo, useState } from 'react'
import { api, type Mode, type PlayerRow, type StatWindow } from '../api'
import { useDataStatus } from '../dataStatus'
import { fmtDate, fmtPct, fmtStat, normalizeName } from '../format'
import { links } from '../router'
import { useApi } from '../useApi'

const features = tableFeatures({
  rowSortingFeature,
  sortedRowModel: createSortedRowModel(),
  sortFns: { basic: sortFn_basic, text: sortFn_text },
})

type Col = ColumnDef<typeof features, PlayerRow>

const WINDOWS: { value: StatWindow; label: string }[] = [
  { value: 'season', label: 'Season' },
  { value: '30', label: 'Last 30 days' },
  { value: '14', label: 'Last 14 days' },
  { value: '7', label: 'Last 7 days' },
]
const MODES: { value: Mode; label: string }[] = [
  { value: 'per_game', label: 'Per game' },
  { value: 'per_36', label: 'Per 36' },
  { value: 'totals', label: 'Totals' },
]
const POSITIONS = [
  { value: 'all', label: 'All' },
  { value: 'G', label: 'Guards' },
  { value: 'F', label: 'Forwards' },
  { value: 'C', label: 'Centers' },
]

// [key, header, tooltip, kind]
const STAT_COLUMNS: [keyof PlayerRow, string, string, 'gp' | 'stat' | 'pct'][] = [
  ['gp', 'GP', 'Games played', 'gp'],
  ['min', 'MIN', 'Minutes (per game, or total in Totals view)', 'stat'],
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

function useColumns(mode: Mode): Col[] {
  return useMemo<Col[]>(
    () => [
      {
        id: 'rank',
        header: '#',
        enableSorting: false,
        cell: () => null, // filled in from the row's position when drawing
      },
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
        cell: ({ getValue }) => (getValue() as string | null) ?? <Badge size="xs" variant="outline" color="gray">FA</Badge>,
      },
      {
        accessorKey: 'position',
        header: 'Pos',
        sortFn: 'text',
        sortUndefined: 'last',
        cell: ({ getValue }) => (getValue() as string | null) ?? '–',
      },
      ...STAT_COLUMNS.map(
        ([key, header, , kind]): Col => ({
          accessorFn: (row) => row[key] ?? undefined,
          id: key,
          header,
          sortFn: 'basic',
          sortDescFirst: true,
          sortUndefined: 'last',
          cell: ({ row }) => {
            const value = row.original[key] as number | null
            if (kind === 'pct') return fmtPct(value)
            if (kind === 'gp') return value
            return fmtStat(value, mode)
          },
        }),
      ),
    ],
    [mode],
  )
}

const TOOLTIPS = Object.fromEntries(STAT_COLUMNS.map(([key, , tip]) => [key, tip]))
const NUMERIC = new Set<string>(['rank', ...STAT_COLUMNS.map(([key]) => key)])

export function PlayersPage() {
  const { status } = useDataStatus()
  const [statWindow, setStatWindow] = useLocalStorage<StatWindow>({ key: 'players.window', defaultValue: 'season' })
  const [mode, setMode] = useLocalStorage<Mode>({ key: 'players.mode', defaultValue: 'per_game' })
  const [search, setSearch] = useState('')
  const [position, setPosition] = useState('all')
  const [team, setTeam] = useState<string | null>(null)
  const [minGp, setMinGp] = useState<number | string>(0)
  const [minMin, setMinMin] = useState<number | string>(0)

  const version = status?.data_version ?? 0
  const { data, error, loading } = useApi(() => api.players(statWindow, mode), [statWindow, mode, version])

  const teams = useMemo(() => {
    const set = new Set((data?.rows ?? []).map((r) => r.team ?? 'FA'))
    return [...set].sort()
  }, [data])

  const rows = useMemo(() => {
    const query = normalizeName(search.trim())
    const gpFloor = Number(minGp) || 0
    const minFloor = Number(minMin) || 0
    return (data?.rows ?? []).filter((r) => {
      if (query && !normalizeName(r.name).includes(query)) return false
      if (position !== 'all' && !(r.position ?? '').includes(position)) return false
      if (team && (r.team ?? 'FA') !== team) return false
      if (r.gp < gpFloor) return false
      // Minutes filter is per game, even in the Totals view.
      const mpg = mode === 'totals' ? (r.min ?? 0) / r.gp : (r.min ?? 0)
      if (mpg < minFloor) return false
      return true
    })
  }, [data, search, position, team, minGp, minMin, mode])

  const columns = useColumns(mode)
  const table = useTable({
    features,
    columns,
    data: rows,
    initialState: { sorting: [{ id: 'pts', desc: true }] },
  })

  const sortedId = table.state.sorting[0]?.id

  return (
    <Stack gap="md">
      <Paper withBorder p="md">
        <Stack gap="sm">
          <Group justify="space-between" align="flex-end" wrap="wrap">
            <SegmentedControl value={statWindow} onChange={(v) => setStatWindow(v as StatWindow)} data={WINDOWS} />
            <SegmentedControl value={mode} onChange={(v) => setMode(v as Mode)} data={MODES} />
          </Group>
          <Group align="flex-end" wrap="wrap" gap="sm">
            <TextInput
              label="Search"
              placeholder="Player name"
              value={search}
              onChange={(e) => setSearch(e.currentTarget.value)}
              w={200}
            />
            <Stack gap={4}>
              <Text size="sm" fw={500}>
                Position
              </Text>
              <SegmentedControl value={position} onChange={setPosition} data={POSITIONS} size="sm" />
            </Stack>
            <Select label="NBA team" placeholder="All teams" data={teams} value={team} onChange={setTeam} clearable searchable w={130} />
            <NumberInput label="Min games" value={minGp} onChange={setMinGp} min={0} w={100} />
            <NumberInput label="Min minutes/game" value={minMin} onChange={setMinMin} min={0} max={48} w={140} />
            <Tooltip label="Rostered vs. free agent in your league needs the Yahoo sync (phase 3)">
              <div>
                <Select label="Availability" data={['All players']} value="All players" disabled w={140} />
              </div>
            </Tooltip>
          </Group>
        </Stack>
      </Paper>

      {error && <Text c="red">Couldn't load players: {error}</Text>}

      {data && data.rows.length > 0 && (
        <Group justify="space-between">
          <Text size="sm" c="dimmed">
            {rows.length} of {data.rows.length} players · {data.window_label} ({fmtDate(data.start_date)} – {fmtDate(data.end_date)}) ·{' '}
            {MODES.find((m) => m.value === mode)?.label}. Click a column header to sort.
            {mode === 'per_36' && Number(minMin) < 10 && ' Tip: set Min minutes/game to about 15 so short garbage-time stints don’t top the list.'}
          </Text>
          {loading && <Loader size="xs" />}
        </Group>
      )}

      {!data && loading && <Loader />}

      {data && data.rows.length > 0 && (
        // The table scrolls inside its own box so the column headers stay visible.
        <Table.ScrollContainer minWidth={900} maxHeight="calc(100vh - 120px)" type="native">
          <Table striped highlightOnHover stickyHeader verticalSpacing={4} horizontalSpacing="xs" fz="sm">
            <Table.Thead>
              {table.getHeaderGroups().map((group) => (
                <Table.Tr key={group.id}>
                  {group.headers.map((header) => {
                    const sorted = header.column.getIsSorted()
                    const label = flexRender(header.column.columnDef.header, header.getContext())
                    const numeric = NUMERIC.has(header.column.id)
                    return (
                      <Table.Th key={header.id} ta={numeric ? 'right' : 'left'} style={{ whiteSpace: 'nowrap' }}>
                        {header.column.getCanSort() ? (
                          <Tooltip label={TOOLTIPS[header.column.id] ?? 'Sort'} disabled={!TOOLTIPS[header.column.id]} openDelay={400}>
                            <UnstyledButton onClick={header.column.getToggleSortingHandler()} fw={700} fz="sm">
                              {label}
                              {sorted === 'desc' ? ' ▼' : sorted === 'asc' ? ' ▲' : ''}
                            </UnstyledButton>
                          </Tooltip>
                        ) : (
                          label
                        )}
                      </Table.Th>
                    )
                  })}
                </Table.Tr>
              ))}
            </Table.Thead>
            <Table.Tbody>
              {table.getRowModel().rows.map((row, i) => (
                <Table.Tr key={row.id}>
                  {row.getAllCells().map((cell) => (
                    <Table.Td
                      key={cell.id}
                      ta={NUMERIC.has(cell.column.id) ? 'right' : 'left'}
                      fw={cell.column.id === sortedId ? 700 : undefined}
                      c={cell.column.id === 'rank' ? 'dimmed' : undefined}
                      style={{ fontVariantNumeric: 'tabular-nums' }}
                    >
                      {cell.column.id === 'rank' ? i + 1 : flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </Table.Td>
                  ))}
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}

      {data && data.rows.length > 0 && rows.length === 0 && <Text c="dimmed">No players match these filters.</Text>}
    </Stack>
  )
}
