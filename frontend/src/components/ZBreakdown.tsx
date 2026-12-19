// Player page: z-score per category for each time window, with a chart.
import { Anchor, Group, Paper, SegmentedControl, Table, Text, Title } from '@mantine/core'
import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CATEGORIES, type Category, type PlayerDetail, type StatWindow } from '../api'
import { fmtZ, zBackground } from '../format'
import { links } from '../router'

type WindowInfo = PlayerDetail['windows'][number]

function RankCell({ z }: { z: NonNullable<WindowInfo['z']> }) {
  const change = z.rank_change
  return (
    <Text span style={{ whiteSpace: 'nowrap' }}>
      <b>#{z.rank}</b>
      <Text span size="xs" c="dimmed">
        {' '}
        of {z.players_ranked}
      </Text>
      {change !== 0 && (
        <Text span size="xs" c={change > 0 ? 'green' : 'red'} fw={600}>
          {' '}
          {change > 0 ? '▲' : '▼'}
          {Math.abs(change)}
        </Text>
      )}
    </Text>
  )
}

export function ZBreakdown({ windows, punted }: { windows: WindowInfo[]; punted: Category[] }) {
  const [chartWindow, setChartWindow] = useState<StatWindow>('season')
  const shown = windows.find((w) => w.window === chartWindow)?.z
  const chartData = CATEGORIES.map((c) => ({
    label: c.label,
    z: shown ? shown[`z_${c.key}` as const] : 0,
    punted: punted.includes(c.key),
  }))
  const puntLabels = CATEGORIES.filter((c) => punted.includes(c.key)).map((c) => c.label)

  return (
    <Paper withBorder p="md">
      <Group justify="space-between" mb={4}>
        <Title order={4}>Z-score breakdown (per game)</Title>
        <SegmentedControl
          size="xs"
          value={chartWindow}
          onChange={(v) => setChartWindow(v as StatWindow)}
          data={windows.map((w) => ({ value: w.window, label: w.label.replace('Last ', 'L').replace(' days', ''), disabled: !w.z }))}
        />
      </Group>
      <Text size="sm" c="dimmed" mb="sm">
        How far above (green) or below (red) a typical fantasy starter he is in each category.{' '}
        {puntLabels.length ? `Punted (grey, not in the total): ${puntLabels.join(', ')}. ` : ''}
        <Anchor href={links.rankings} size="sm">
          {puntLabels.length ? 'Change punts' : 'Set punts'}
        </Anchor>
      </Text>

      {shown ? (
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chartData} margin={{ top: 5, right: 10, bottom: 5, left: -15 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--mantine-color-default-border)" vertical={false} />
            <XAxis dataKey="label" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} domain={[(min: number) => Math.min(-1, Math.floor(min)), (max: number) => Math.max(1, Math.ceil(max))]} />
            <ReferenceLine y={0} stroke="var(--mantine-color-dimmed)" />
            <Tooltip
              formatter={(v) => [fmtZ(Number(v)), 'z-score']}
              contentStyle={{ background: 'var(--mantine-color-body)', borderColor: 'var(--mantine-color-default-border)' }}
            />
            <Bar dataKey="z" isAnimationActive={false}>
              {chartData.map((d) => (
                <Cell
                  key={d.label}
                  fill={d.punted ? 'var(--mantine-color-gray-4)' : d.z >= 0 ? 'var(--mantine-color-green-6)' : 'var(--mantine-color-red-6)'}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <Text c="dimmed">No games in this window.</Text>
      )}

      <Table.ScrollContainer minWidth={800} type="native" mt="sm">
        <Table fz="sm" verticalSpacing={4} style={{ fontVariantNumeric: 'tabular-nums' }}>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Window</Table.Th>
              <Table.Th>Rank</Table.Th>
              <Table.Th ta="right">Total</Table.Th>
              {CATEGORIES.map((c) => (
                <Table.Th
                  key={c.key}
                  ta="right"
                  c={punted.includes(c.key) ? 'dimmed' : undefined}
                  style={{ textDecoration: punted.includes(c.key) ? 'line-through' : undefined }}
                >
                  {c.label}
                </Table.Th>
              ))}
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {windows.map((w) => (
              <Table.Tr key={w.window}>
                <Table.Td style={{ whiteSpace: 'nowrap' }}>{w.label}</Table.Td>
                {w.z ? (
                  <>
                    <Table.Td>
                      <RankCell z={w.z} />
                    </Table.Td>
                    <Table.Td ta="right" fw={700}>
                      {fmtZ(w.z.z_total)}
                    </Table.Td>
                    {CATEGORIES.map((c) => {
                      const value = w.z![`z_${c.key}` as const]
                      const isPunted = punted.includes(c.key)
                      return (
                        <Table.Td
                          key={c.key}
                          ta="right"
                          c={isPunted ? 'dimmed' : undefined}
                          style={{ background: isPunted ? undefined : zBackground(value) }}
                        >
                          {fmtZ(value, 1)}
                        </Table.Td>
                      )
                    })}
                  </>
                ) : (
                  <Table.Td colSpan={CATEGORIES.length + 2} c="dimmed">
                    No games in this window
                  </Table.Td>
                )}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
      <Text size="xs" c="dimmed" mt={4}>
        Rank is among every player with a game in that window{punted.length ? '; ▲/▼ is the change compared with no punts' : ''}.
      </Text>
    </Paper>
  )
}
