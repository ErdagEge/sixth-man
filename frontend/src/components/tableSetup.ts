// TanStack Table setup shared by the player tables.
import {
  createSortedRowModel,
  rowSortingFeature,
  sortFn_basic,
  sortFn_text,
  tableFeatures,
  type ColumnDef,
} from '@tanstack/react-table'
import type { CSSProperties } from 'react'
import type { PlayerRow } from '../api'

export const features = tableFeatures({
  rowSortingFeature,
  sortedRowModel: createSortedRowModel(),
  sortFns: { basic: sortFn_basic, text: sortFn_text },
  columnMeta: {} as {
    numeric?: boolean
    tooltip?: string
    /** Greyed out, e.g. a punted category. */
    muted?: boolean
    cellStyle?: (row: PlayerRow) => CSSProperties | undefined
  },
})

export type Col = ColumnDef<typeof features, PlayerRow>
