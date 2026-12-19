import { Anchor, Group, Loader, Paper, SegmentedControl, Stack, Text } from '@mantine/core'
import { useLocalStorage } from '@mantine/hooks'
import { useMemo, useState } from 'react'
import { api, CATEGORIES, type Mode, type StatWindow } from '../api'
import { PlayerFilters } from '../components/PlayerFilters'
import { gpColumn, minutesColumn, playerColumns, statColumns, totalColumn, zColumns } from '../components/playerColumns'
import { PlayerTable } from '../components/PlayerTable'
import { useDataStatus } from '../dataStatus'
import { applyFilters, NO_FILTERS } from '../filters'
import { fmtDate } from '../format'
import { WINDOWS } from '../options'
import { links } from '../router'
import { useApi } from '../useApi'

const MODES: { value: Mode; label: string }[] = [
  { value: 'per_game', label: 'Per game' },
  { value: 'per_36', label: 'Per 36' },
  { value: 'totals', label: 'Totals' },
]
type View = 'stats' | 'z'

export function PlayersPage() {
  const { status } = useDataStatus()
  const [statWindow, setStatWindow] = useLocalStorage<StatWindow>({ key: 'players.window', defaultValue: 'season' })
  const [mode, setMode] = useLocalStorage<Mode>({ key: 'players.mode', defaultValue: 'per_game' })
  const [view, setView] = useLocalStorage<View>({ key: 'players.view', defaultValue: 'stats' })
  const [filters, setFilters] = useState(NO_FILTERS)

  // Z-scores exist per game and for totals, not per 36.
  const zView = view === 'z' && mode !== 'per_36'
  const chooseView = (next: View) => {
    if (next === 'z' && mode === 'per_36') setMode('per_game')
    setView(next)
  }

  const version = status?.data_version ?? 0
  const { data, error, loading } = useApi(() => api.players(statWindow, mode), [statWindow, mode, version])
  const allRows = useMemo(() => data?.rows ?? [], [data])
  const rows = useMemo(() => applyFilters(allRows, filters, mode), [allRows, filters, mode])
  const punted = useMemo(() => data?.zscores?.punted ?? [], [data])

  const columns = useMemo(
    () =>
      zView
        ? [...playerColumns, gpColumn, minutesColumn(mode), ...zColumns(punted), totalColumn(punted)]
        : [...playerColumns, gpColumn, minutesColumn(mode), ...statColumns(mode)],
    [zView, mode, punted],
  )
  const tableKey = `${zView ? 'z' : 'stats'}-${punted.join(',')}`

  return (
    <Stack gap="md">
      <Paper withBorder p="md">
        <Stack gap="sm">
          <Group justify="space-between" align="flex-end" wrap="wrap">
            <SegmentedControl value={statWindow} onChange={(v) => setStatWindow(v as StatWindow)} data={WINDOWS} />
            <Group gap="sm">
              <SegmentedControl
                value={view}
                onChange={(v) => chooseView(v as View)}
                data={[
                  { value: 'stats', label: 'Stats' },
                  { value: 'z', label: 'Z-scores' },
                ]}
              />
              <SegmentedControl
                value={mode}
                onChange={(v) => setMode(v as Mode)}
                data={MODES.map((m) => ({ ...m, disabled: view === 'z' && m.value === 'per_36' }))}
              />
            </Group>
          </Group>
          <PlayerFilters rows={allRows} value={filters} onChange={setFilters} />
        </Stack>
      </Paper>

      {error && <Text c="red">Couldn't load players: {error}</Text>}

      {data && allRows.length > 0 && (
        <Group justify="space-between" align="flex-start" wrap="nowrap">
          <Stack gap={2}>
            <Text size="sm" c="dimmed">
              {rows.length} of {allRows.length} players · {data.window_label} ({fmtDate(data.start_date)} – {fmtDate(data.end_date)}) ·{' '}
              {MODES.find((m) => m.value === mode)?.label}. Click a column header to sort.
              {mode === 'per_36' && Number(filters.minMin) < 10 && ' Tip: set Min minutes/game to about 15 so short garbage-time stints don’t top the list.'}
            </Text>
            {zView && data.zscores && (
              <Text size="sm" c="dimmed">
                Z-scores compare each player with the top {data.zscores.pool_size} players ({data.zscores.league_teams} teams ×{' '}
                {data.zscores.roster_size} roster spots). Total{' '}
                {punted.length ? (
                  <>
                    leaves out your punts ({CATEGORIES.filter((c) => punted.includes(c.key)).map((c) => c.label).join(', ')}):{' '}
                    <Anchor href={links.rankings} size="sm">
                      change them on Rankings
                    </Anchor>
                    .
                  </>
                ) : (
                  <>
                    counts all 9 categories (no punts set on{' '}
                    <Anchor href={links.rankings} size="sm">
                      Rankings
                    </Anchor>
                    ).
                  </>
                )}
              </Text>
            )}
          </Stack>
          {loading && <Loader size="xs" />}
        </Group>
      )}

      {!data && loading && <Loader />}

      {allRows.length > 0 && (
        <PlayerTable
          key={tableKey}
          rows={rows}
          columns={columns}
          initialSort={[{ id: zView ? 'z_total' : 'pts', desc: true }]}
          numbered
        />
      )}

      {allRows.length > 0 && rows.length === 0 && <Text c="dimmed">No players match these filters.</Text>}
    </Stack>
  )
}
