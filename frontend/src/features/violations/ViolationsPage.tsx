import { useEffect, useMemo, useState } from 'react'
import { createColumnHelper } from '@tanstack/react-table'
import type { ColumnDef } from '@tanstack/react-table'
import { useNavigate } from 'react-router-dom'
import { Download, ShieldAlert } from 'lucide-react'
import type { ViolationRow } from '@/api/schemas'
import { usePolicyRules, useViolations } from '@/api/queries'
import { DataTable } from '@/components/data/DataTable'
import { ErrorState } from '@/components/data/ErrorState'
import { FilterBar } from '@/components/data/FilterBar'
import { PageHeader } from '@/components/layout/PageHeader'
import { RuleChip } from '@/components/data/RuleChip'
import { SeverityBadge } from '@/components/data/SeverityBadge'
import { VerdictBadge } from '@/components/data/VerdictBadge'
import { Button } from '@/components/ui/primitives'
import { useUrlFilters } from '@/hooks/useUrlFilters'

const column = createColumnHelper<ViolationRow>()

export function ViolationsPage() {
  const navigate = useNavigate()
  const { values } = useUrlFilters()
  const [cursor, setCursor] = useState<number | undefined>()
  const [history, setHistory] = useState<(number | undefined)[]>([])
  const rules = usePolicyRules()
  useEffect(() => {
    setCursor(undefined)
    setHistory([])
  }, [values.rule, values.severity, values.agent, values.campaign, values.since, values.until])
  const filters = useMemo(() => ({ ...values, cursor, limit: 50 }), [values, cursor])
  const result = useViolations(filters)
  const columns = useMemo(
    () =>
      [
        column.accessor('call_id', {
          header: 'Call ID',
          cell: (info) => <span className="mono text-[11px] text-ink">{info.getValue()}</span>,
        }),
        column.accessor((row) => row.payload.rule_id, {
          id: 'rule',
          header: 'Rule',
          cell: (info) => <RuleChip id={info.getValue()} />,
        }),
        column.accessor((row) => row.payload.severity, {
          id: 'severity',
          header: 'Severity',
          cell: (info) => <SeverityBadge severity={info.getValue()} />,
        }),
        column.display({
          id: 'agent',
          header: 'Agent · not returned',
          cell: () => (
            <span className="text-muted" title="The current list endpoint does not return agent_id">
              —
            </span>
          ),
        }),
        column.display({
          id: 'campaign',
          header: 'Campaign · not returned',
          cell: () => (
            <span
              className="text-muted"
              title="The current list endpoint does not return campaign_id"
            >
              —
            </span>
          ),
        }),
        column.display({
          id: 'tier',
          header: 'Tier · not returned',
          cell: () => (
            <span className="text-muted" title="Tier is not included in the verdict schema">
              —
            </span>
          ),
        }),
        column.display({
          id: 'detected_at',
          header: 'Detected at · not returned',
          cell: () => (
            <span className="text-muted" title="The list endpoint omits evaluated_at">
              —
            </span>
          ),
        }),
        column.accessor(() => 'VIOLATION' as const, {
          id: 'verdict',
          header: 'Verdict',
          cell: (info) => <VerdictBadge status={info.getValue()} />,
        }),
      ] as unknown as ColumnDef<ViolationRow, unknown>[],
    [],
  )
  const next = (nextCursor: number) => {
    setHistory((stack) => [...stack, cursor])
    setCursor(nextCursor)
  }
  const previous = () => {
    setHistory((stack) => {
      const copy = [...stack]
      setCursor(copy.pop())
      return copy
    })
  }
  const exportFilteredPage = () => {
    const csv = [
      'call_id,rule,severity,verdict',
      ...(result.data?.items ?? []).map((row) =>
        [row.call_id, row.payload.rule_id, row.payload.severity, 'VIOLATION']
          .map((cell) => `"${cell.replaceAll('"', '""')}"`)
          .join(','),
      ),
    ].join('\n')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    link.download = 'voicewarden-violations.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  }
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Investigation"
        title="Violations"
        description="Filter policy findings and open the source call. Pagination follows the API cursor; the current endpoint omits timestamps and agent/campaign fields."
        action={
          <Button
            size="sm"
            variant="secondary"
            disabled={!result.data?.items.length}
            onClick={exportFilteredPage}
          >
            <Download size={14} />
            Export filtered page
          </Button>
        }
      />
      <FilterBar rules={rules.data?.rules ?? []} />
      {result.isError ? (
        <ErrorState error={result.error} onRetry={() => void result.refetch()} />
      ) : (
        <DataTable
          data={result.data?.items ?? []}
          columns={columns}
          loading={result.isLoading}
          emptyTitle="No violations match these filters"
          emptyDescription="Adjust or clear filters to inspect another set of policy findings."
          nextCursor={result.data?.next_cursor}
          onNext={next}
          canGoBack={history.length > 0}
          onPrevious={previous}
          onRowClick={(row) => navigate(`/calls/${encodeURIComponent(row.call_id)}`)}
          rowLabel={(row) => `${row.payload.severity} ${row.payload.rule_id}, call ${row.call_id}`}
        />
      )}
      {rules.isError && <ErrorState error={rules.error} onRetry={() => void rules.refetch()} />}
      <div className="flex items-start gap-2 rounded-control border border-line/10 bg-white/[.025] p-3 text-[11px] leading-5 text-muted">
        <ShieldAlert size={14} className="mt-0.5 shrink-0 text-amber" />
        <p>
          Rule definitions and severity come from the policy API. Fields not present in the
          violation response are marked as unavailable rather than inferred.
        </p>
      </div>
    </div>
  )
}
