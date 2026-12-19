import { Anchor, Button, Checkbox, Group, Loader, Paper, SegmentedControl, SimpleGrid, Stack, Text, Title } from '@mantine/core'
import { useLocalStorage } from '@mantine/hooks'
import { useEffect, useMemo, useState } from 'react'
import { api, ApiError, CATEGORIES, type Category, type Mode, type PlayerRow, type StatWindow } from '../api'
import { PlayerFilters } from '../components/PlayerFilters'
import {
  gpColumn,
  minutesColumn,
  playerColumns,
  rankChangeColumn,
  rankColumn,
  totalColumn,
  zColumns,
} from '../components/playerColumns'
import { PlayerTable } from '../components/PlayerTable'
import { useDataStatus } from '../dataStatus'
import { applyFilters, NO_FILTERS } from '../filters'
import { fmtDate, fmtZ } from '../format'
import { WINDOWS } from '../options'
import { links } from '../router'
import { useApi } from '../useApi'

type ZMode = Extract<Mode, 'per_game' | 'totals'>
const labelOf = (key: Category) => CATEGORIES.find((c) => c.key === key)!.label

function PuntPanel({ saved, onSave, saving, error }: { saved: Category[]; onSave: (p: Category[]) => void; saving: boolean; error: string | null }) {
  return (
    <Paper withBorder p="md">
      <Group justify="space-between" align="flex-start">
        <Stack gap={4}>
          <Title order={4}>Punt categories</Title>
          <Text size="sm" c="dimmed">
            Tick the categories you're giving up on. They're left out of every total and saved automatically.
          </Text>
        </Stack>
        <Group gap="xs">
          {saving && <Loader size="xs" />}
          <Button variant="subtle" size="xs" onClick={() => onSave([])} disabled={saved.length === 0 || saving}>
            Clear punts
          </Button>
        </Group>
      </Group>
      <Checkbox.Group value={saved} onChange={(v) => onSave(v as Category[])} mt="sm">
        <Group gap="lg">
          {CATEGORIES.map((c) => (
            <Checkbox
              key={c.key}
              value={c.key}
              label={c.label}
              // At least one category has to count.
              disabled={saving || (saved.length === CATEGORIES.length - 1 && !saved.includes(c.key))}
            />
          ))}
        </Group>
      </Checkbox.Group>
      {error && (
        <Text c="red" size="sm" mt="xs">
          Couldn't save punts: {error}
        </Text>
      )}
    </Paper>
  )
}

function PuntTargets({ rows, punted, poolSize }: { rows: PlayerRow[]; punted: Category[]; poolSize: number }) {
  // Players who climb the most and end up inside the pool (fantasy-relevant).
  const risers = useMemo(
    () =>
      rows
        .filter((r) => (r.rank ?? Infinity) <= poolSize && (r.rank_change ?? 0) > 0)
        .sort((a, b) => (b.rank_change ?? 0) - (a.rank_change ?? 0))
        .slice(0, 9),
    [rows, poolSize],
  )
  if (!risers.length) return null
  return (
    <Paper withBorder p="md">
      <Title order={4}>Punt targets</Title>
      <Text size="sm" c="dimmed" mb="sm">
        The players who climb most when punting {punted.map(labelOf).join(' and ')}, among the top {poolSize}.
      </Text>
      <SimpleGrid cols={{ base: 1, sm: 3 }} spacing="xs">
        {risers.map((r) => {
          const lost = punted.reduce((sum, c) => sum + ((r[`z_${c}` as keyof PlayerRow] as number | undefined) ?? 0), 0)
          return (
            <Group key={r.player_id} gap="xs" wrap="nowrap">
              <Text c="green" fw={700} w={44} ta="right" style={{ fontVariantNumeric: 'tabular-nums' }}>
                ▲{r.rank_change}
              </Text>
              <div>
                <Anchor href={links.player(r.player_id)} fw={500} size="sm">
                  {r.name}
                </Anchor>
                <Text size="xs" c="dimmed">
                  #{r.rank_all} → #{r.rank} · {punted.map(labelOf).join('+')} z {fmtZ(lost, 1)}
                </Text>
              </div>
            </Group>
          )
        })}
      </SimpleGrid>
    </Paper>
  )
}

export function RankingsPage() {
  const { status } = useDataStatus()
  const [statWindow, setStatWindow] = useLocalStorage<StatWindow>({ key: 'rankings.window', defaultValue: 'season' })
  const [mode, setMode] = useLocalStorage<ZMode>({ key: 'rankings.mode', defaultValue: 'per_game' })
  const [filters, setFilters] = useState(NO_FILTERS)

  const [saved, setSaved] = useState<Category[] | null>(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  useEffect(() => {
    api
      .punts()
      .then((r) => setSaved(r.punted))
      .catch((err: unknown) => setSaveError(err instanceof Error ? err.message : String(err)))
  }, [])

  const savePunts = async (next: Category[]) => {
    setSaving(true)
    setSaveError(null)
    try {
      setSaved((await api.savePunts(next)).punted)
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : String(err))
    } finally {
      setSaving(false)
    }
  }

  const version = status?.data_version ?? 0
  const puntKey = saved?.join(',') ?? 'loading'
  const { data, error, loading } = useApi(() => api.players(statWindow, mode), [statWindow, mode, version, puntKey])
  const allRows = useMemo(() => data?.rows ?? [], [data])
  const rows = useMemo(() => applyFilters(allRows, filters, mode), [allRows, filters, mode])
  const punted = useMemo(() => data?.zscores?.punted ?? [], [data])

  const columns = useMemo(
    () => [rankColumn, rankChangeColumn, ...playerColumns, gpColumn, minutesColumn(mode), totalColumn(punted), ...zColumns(punted)],
    [mode, punted],
  )

  return (
    <Stack gap="md">
      <Title order={2}>Punt rankings</Title>
      {saved && <PuntPanel saved={saved} onSave={savePunts} saving={saving} error={saveError} />}

      <Paper withBorder p="md">
        <Stack gap="sm">
          <Group justify="space-between" wrap="wrap">
            <SegmentedControl value={statWindow} onChange={(v) => setStatWindow(v as StatWindow)} data={WINDOWS} />
            <SegmentedControl
              value={mode}
              onChange={(v) => setMode(v as ZMode)}
              data={[
                { value: 'per_game', label: 'Per game' },
                { value: 'totals', label: 'Totals' },
              ]}
            />
          </Group>
          <PlayerFilters rows={allRows} value={filters} onChange={setFilters} />
        </Stack>
      </Paper>

      {error && <Text c="red">Couldn't load rankings: {error}</Text>}

      {data?.zscores && punted.length > 0 && <PuntTargets rows={allRows} punted={punted} poolSize={data.zscores.pool_size} />}

      {data?.zscores && allRows.length > 0 && (
        <Group justify="space-between" align="flex-start" wrap="nowrap">
          <Text size="sm" c="dimmed">
            {rows.length} of {allRows.length} players · {data.window_label} ({fmtDate(data.start_date)} – {fmtDate(data.end_date)}) ·{' '}
            {mode === 'totals' ? 'Totals' : 'Per game'}. Each z-score compares a player with the top {data.zscores.pool_size}{' '}
            ({data.zscores.league_teams} teams × {data.zscores.roster_size} roster spots, players with at least {data.zscores.pool_min_gp}{' '}
            {data.zscores.pool_min_gp === 1 ? 'game' : 'games'}). FG% and FT% use volume impact against the pool's{' '}
            {data.zscores.pool_fg_pct.toFixed(3).slice(1)} FG% and {data.zscores.pool_ft_pct.toFixed(3).slice(1)} FT%.{' '}
            {punted.length > 0 ? '± is the change in rank compared with no punts.' : 'Tick categories above to punt them.'}
          </Text>
          {loading && <Loader size="xs" />}
        </Group>
      )}

      {!data && loading && <Loader />}

      {allRows.length > 0 && (
        <PlayerTable key={punted.join(',')} rows={rows} columns={columns} initialSort={[{ id: 'rank', desc: false }]} />
      )}
      {allRows.length > 0 && rows.length === 0 && <Text c="dimmed">No players match these filters.</Text>}
    </Stack>
  )
}
