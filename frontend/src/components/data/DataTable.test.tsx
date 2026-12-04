import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createColumnHelper, type ColumnDef } from '@tanstack/react-table'
import { DataTable } from './DataTable'

type Row = { call_id: string }
const column = createColumnHelper<Row>()
const columns = [column.accessor('call_id', { header: 'Call ID' })] as unknown as ColumnDef<
  Row,
  unknown
>[]

describe('DataTable cursor pagination', () => {
  it('requests the next cursor and does not display page numbers', async () => {
    const onNext = vi.fn()
    render(
      <DataTable
        data={[{ call_id: 'call-1' }]}
        columns={columns}
        nextCursor={18}
        onNext={onNext}
        emptyTitle="Empty"
        emptyDescription="No rows"
      />,
    )
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    expect(onNext).toHaveBeenCalledWith(18)
    expect(screen.getByText(/Cursor pagination/)).toBeInTheDocument()
    expect(screen.queryByText(/Page \d/)).not.toBeInTheDocument()
  })

  it('sorts an accessor column from its header', async () => {
    render(
      <DataTable
        data={[{ call_id: 'b' }, { call_id: 'a' }]}
        columns={columns}
        emptyTitle="Empty"
        emptyDescription="No rows"
      />,
    )
    await userEvent.click(screen.getByRole('button', { name: 'Call ID' }))
    const cells = screen.getAllByRole('cell')
    expect(cells[0]).toHaveTextContent('a')
  })
})
