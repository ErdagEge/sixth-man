// The big sortable player table, shared by the Players and Rankings pages.
import { Table, Tooltip, UnstyledButton } from '@mantine/core'
import { flexRender, useTable, type SortingState } from '@tanstack/react-table'
import type { PlayerRow } from '../api'
import { features, type Col } from './tableSetup'


interface PlayerTableProps {
  rows: PlayerRow[]
  columns: Col[]
  initialSort: SortingState
  /** Show a "#" column with each row's position in the current sort. */
  numbered?: boolean
}

export function PlayerTable({ rows, columns, initialSort, numbered = false }: PlayerTableProps) {
  const table = useTable({ features, columns, data: rows, initialState: { sorting: initialSort } })
  const sortedId = table.state.sorting[0]?.id

  return (
    // The table scrolls inside its own box so the column headers stay visible.
    <Table.ScrollContainer minWidth={900} maxHeight="calc(100vh - 120px)" type="native">
      <Table striped highlightOnHover stickyHeader verticalSpacing={4} horizontalSpacing={6} fz="sm">
        <Table.Thead>
          {table.getHeaderGroups().map((group) => (
            <Table.Tr key={group.id}>
              {numbered && <Table.Th ta="right">#</Table.Th>}
              {group.headers.map((header) => {
                const meta = header.column.columnDef.meta
                const sorted = header.column.getIsSorted()
                const label = flexRender(header.column.columnDef.header, header.getContext())
                return (
                  <Table.Th
                    key={header.id}
                    ta={meta?.numeric ? 'right' : 'left'}
                    style={{ whiteSpace: 'nowrap', textDecoration: meta?.muted ? 'line-through' : undefined }}
                    c={meta?.muted ? 'dimmed' : undefined}
                  >
                    <Tooltip label={meta?.tooltip ?? ''} disabled={!meta?.tooltip} openDelay={400} multiline maw={260}>
                      <UnstyledButton onClick={header.column.getToggleSortingHandler()} fw={700} fz="sm" c="inherit">
                        {label}
                        {sorted === 'desc' ? ' ▼' : sorted === 'asc' ? ' ▲' : ''}
                      </UnstyledButton>
                    </Tooltip>
                  </Table.Th>
                )
              })}
            </Table.Tr>
          ))}
        </Table.Thead>
        <Table.Tbody>
          {table.getRowModel().rows.map((row, i) => (
            <Table.Tr key={row.original.player_id}>
              {numbered && (
                <Table.Td ta="right" c="dimmed">
                  {i + 1}
                </Table.Td>
              )}
              {row.getAllCells().map((cell) => {
                const meta = cell.column.columnDef.meta
                return (
                  <Table.Td
                    key={cell.id}
                    ta={meta?.numeric ? 'right' : 'left'}
                    fw={cell.column.id === sortedId ? 700 : undefined}
                    c={meta?.muted ? 'dimmed' : undefined}
                    style={{ fontVariantNumeric: 'tabular-nums', ...meta?.cellStyle?.(row.original) }}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </Table.Td>
                )
              })}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  )
}
