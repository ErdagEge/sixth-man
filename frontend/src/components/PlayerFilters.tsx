// Search and filter controls shared by the Players and Rankings pages.
import { Group, NumberInput, SegmentedControl, Select, Stack, Text, TextInput, Tooltip } from '@mantine/core'
import { useMemo } from 'react'
import type { PlayerRow } from '../api'
import type { Filters } from '../filters'

const POSITIONS = [
  { value: 'all', label: 'All' },
  { value: 'G', label: 'Guards' },
  { value: 'F', label: 'Forwards' },
  { value: 'C', label: 'Centers' },
]

export function PlayerFilters({ rows, value, onChange }: { rows: PlayerRow[]; value: Filters; onChange: (f: Filters) => void }) {
  const teams = useMemo(() => [...new Set(rows.map((r) => r.team ?? 'FA'))].sort(), [rows])
  const set = (patch: Partial<Filters>) => onChange({ ...value, ...patch })

  return (
    <Group align="flex-end" wrap="wrap" gap="sm">
      <TextInput
        label="Search"
        placeholder="Player name"
        value={value.search}
        onChange={(e) => set({ search: e.currentTarget.value })}
        w={190}
      />
      <Stack gap={4}>
        <Text size="sm" fw={500}>
          Position
        </Text>
        <SegmentedControl value={value.position} onChange={(position) => set({ position })} data={POSITIONS} size="sm" />
      </Stack>
      <Select
        label="NBA team"
        placeholder="All teams"
        data={teams}
        value={value.team}
        onChange={(team) => set({ team })}
        clearable
        searchable
        w={120}
      />
      <NumberInput label="Min games" value={value.minGp} onChange={(minGp) => set({ minGp })} min={0} w={95} />
      <NumberInput label="Min minutes/game" value={value.minMin} onChange={(minMin) => set({ minMin })} min={0} max={48} w={135} />
      <Tooltip label="Rostered vs. free agent in your league needs the Yahoo sync (phase 3)">
        <div>
          <Select label="Availability" data={['All players']} value="All players" disabled w={125} />
        </div>
      </Tooltip>
    </Group>
  )
}
