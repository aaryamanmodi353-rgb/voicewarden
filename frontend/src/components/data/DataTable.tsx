import { useMemo, useState, type KeyboardEvent } from 'react'
import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { ChevronLeft, ChevronRight, Columns3, Rows3, Table2 } from 'lucide-react'
import { EmptyState } from './EmptyState'
import { LoadingState } from './LoadingState'
import { useUiStore } from '@/state/uiStore'
import {
  Button,
  Checkbox,
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/primitives'

export function DataTable<TData>({
  data,
  columns,
  loading,
  emptyTitle,
  emptyDescription,
  nextCursor,
  onNext,
  canGoBack,
  onPrevious,
  onRowClick,
  rowLabel,
}: {
  data: TData[]
  columns: ColumnDef<TData, unknown>[]
  loading?: boolean
  emptyTitle: string
  emptyDescription: string
  nextCursor?: number | null
  onNext?: (cursor: number) => void
  canGoBack?: boolean
  onPrevious?: () => void
  onRowClick?: (row: TData) => void
  rowLabel?: (row: TData) => string
}) {
  const dense = useUiStore((state) => state.dense)
  const toggleDensity = useUiStore((state) => state.toggleDensity)
  const [visibility, setVisibility] = useState<VisibilityState>({})
  const [sorting, setSorting] = useState<SortingState>([])
  const table = useReactTable({
    data,
    columns,
    state: { columnVisibility: visibility, sorting },
    onColumnVisibilityChange: setVisibility,
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })
  const rows = table.getRowModel().rows
  const csv = useMemo(() => {
    const headers = table.getVisibleLeafColumns().map((column) => column.id)
    return [
      headers,
      ...rows.map((row) => row.getVisibleCells().map((cell) => String(cell.getValue() ?? ''))),
    ]
      .map((row) => row.map((cell) => `"${cell.replaceAll('"', '""')}"`).join(','))
      .join('\n')
  }, [rows, table])
  const exportPage = () => {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    link.download = 'voicewarden-violations.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  }
  const handleRowKey = (event: KeyboardEvent<HTMLTableRowElement>, index: number, row: TData) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      onRowClick?.(row)
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      document.querySelector<HTMLTableRowElement>(`[data-row-index="${index + 1}"]`)?.focus()
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault()
      document.querySelector<HTMLTableRowElement>(`[data-row-index="${index - 1}"]`)?.focus()
    }
  }
  return (
    <div className="solid-glass overflow-hidden rounded-card">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line/10 px-3 py-2">
        <span className="text-xs text-muted">
          {loading ? 'Loading records…' : `${data.length} records in this result`}
        </span>
        <div className="flex items-center gap-1.5">
          <Button variant="ghost" size="sm" onClick={toggleDensity} aria-pressed={dense}>
            <Rows3 size={14} />
            {dense ? 'Comfortable' : 'Compact'}
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm">
                <Columns3 size={14} />
                Columns
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              {table.getAllLeafColumns().map((column) => (
                <DropdownMenuItem key={column.id} onSelect={(event) => event.preventDefault()}>
                  <Checkbox
                    checked={column.getIsVisible()}
                    onCheckedChange={(checked) => column.toggleVisibility(Boolean(checked))}
                  />
                  <span className="capitalize">{column.id.replaceAll('_', ' ')}</span>
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
          <Button variant="ghost" size="sm" onClick={exportPage} disabled={!data.length}>
            <Table2 size={14} />
            Export page
          </Button>
        </div>
      </div>
      {loading ? (
        <div className="p-4">
          <LoadingState rows={5} />
        </div>
      ) : data.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <div className="scrollbar-subtle max-h-[68vh] overflow-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="sticky top-0 z-10 bg-[rgb(var(--surface-strong))] text-[10px] uppercase tracking-[.12em] text-muted">
              <tr>
                {table.getHeaderGroups().map((group) =>
                  group.headers.map((header) => (
                    <th
                      key={header.id}
                      aria-sort={
                        header.column.getIsSorted() === 'asc'
                          ? 'ascending'
                          : header.column.getIsSorted() === 'desc'
                            ? 'descending'
                            : 'none'
                      }
                      className="whitespace-nowrap border-b border-line/15 px-3 py-3 font-semibold"
                    >
                      {header.isPlaceholder ? null : header.column.getCanSort() ? (
                        <button
                          type="button"
                          className="inline-flex items-center gap-1.5 hover:text-ink"
                          onClick={header.column.getToggleSortingHandler()}
                        >
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          {header.column.getIsSorted() === 'asc'
                            ? '↑'
                            : header.column.getIsSorted() === 'desc'
                              ? '↓'
                              : ''}
                        </button>
                      ) : (
                        flexRender(header.column.columnDef.header, header.getContext())
                      )}
                    </th>
                  )),
                )}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, index) => (
                <tr
                  key={row.id}
                  data-row-index={index}
                  tabIndex={onRowClick ? 0 : undefined}
                  aria-label={onRowClick ? rowLabel?.(row.original) : undefined}
                  onClick={() => onRowClick?.(row.original)}
                  onKeyDown={(event) => handleRowKey(event, index, row.original)}
                  className={`${onRowClick ? 'cursor-pointer focus-visible:bg-accent/10' : ''} border-b border-line/[.08] text-ink/90 transition-colors hover:bg-white/[.035] ${dense ? '[&>td]:py-2' : '[&>td]:py-3.5'}`}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="max-w-64 truncate px-3 align-middle">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="flex items-center justify-between border-t border-line/10 px-3 py-2">
        <span className="text-[11px] text-muted">Cursor pagination · no page numbers</span>
        <div className="flex gap-1">
          <Button variant="ghost" size="sm" disabled={!canGoBack} onClick={onPrevious}>
            <ChevronLeft size={14} />
            Previous
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={!nextCursor || !onNext}
            onClick={() => nextCursor && onNext?.(nextCursor)}
          >
            Next
            <ChevronRight size={14} />
          </Button>
        </div>
      </div>
    </div>
  )
}
