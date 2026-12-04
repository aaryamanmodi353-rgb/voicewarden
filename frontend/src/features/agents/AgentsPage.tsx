import { useMemo } from 'react'
import { createColumnHelper } from '@tanstack/react-table'
import { useNavigate } from 'react-router-dom'
import { Bot } from 'lucide-react'
import { useAgents } from '@/api/queries'
import type { AgentStatsSchema } from '@/api/schemas'
import type { ColumnDef } from '@tanstack/react-table'
import type { z } from 'zod'
import { DataTable } from '@/components/data/DataTable'
import { ErrorState } from '@/components/data/ErrorState'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { Badge } from '@/components/ui/primitives'

type AgentRow = z.infer<typeof AgentStatsSchema>['agents'][number]
const col = createColumnHelper<AgentRow>()

export function AgentsPage() {
  const navigate = useNavigate()
  const query = useAgents()
  const data = query.data?.agents ?? []
  const max = Math.max(1, ...data.map((item) => item.violations))
  const columns = useMemo(
    () =>
      [
        col.accessor('agent_id', {
          header: 'Agent',
          cell: (info) => <span className="mono text-xs">{info.getValue()}</span>,
        }),
        col.accessor('violations', {
          header: 'Violations',
          cell: (info) => <Badge tone="rose">{info.getValue()}</Badge>,
        }),
        col.display({
          id: 'calls',
          header: 'Calls · not returned',
          cell: () => <span className="text-muted">—</span>,
        }),
        col.display({
          id: 'rate',
          header: 'Violation rate · not returned',
          cell: () => <span className="text-muted">—</span>,
        }),
        col.display({
          id: 'top_rule',
          header: 'Top rule · not returned',
          cell: () => <span className="text-muted">—</span>,
        }),
        col.display({
          id: 'review',
          header: 'Review count · not returned',
          cell: () => <span className="text-muted">—</span>,
        }),
      ] as unknown as ColumnDef<AgentRow, unknown>[],
    [],
  )
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Fleet attribution"
        title="Agents"
        description="Ranked agent identifiers by persisted violation count."
      />
      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <DataTable
          data={data}
          columns={columns}
          loading={query.isLoading}
          emptyTitle="No agent violations"
          emptyDescription="The stats endpoint has no violating agent records to display."
          onRowClick={(agent) =>
            navigate(`/violations?agent=${encodeURIComponent(agent.agent_id)}`)
          }
          rowLabel={(agent) => `Agent ${agent.agent_id}, ${agent.violations} violations`}
        />
      )}
      <GlassPanel
        title="Ranked violations"
        description="Relative counts returned by /v1/stats/agents"
      >
        {data.length ? (
          <div className="space-y-3">
            {data
              .slice()
              .sort((a, b) => b.violations - a.violations)
              .map((agent, index) => (
                <button
                  type="button"
                  key={agent.agent_id}
                  onClick={() =>
                    navigate(`/violations?agent=${encodeURIComponent(agent.agent_id)}`)
                  }
                  className="grid w-full grid-cols-[30px_minmax(100px,180px)_1fr_50px] items-center gap-3 text-left"
                >
                  <span className="mono text-[10px] text-muted">
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <span className="mono truncate text-xs text-ink">{agent.agent_id}</span>
                  <span className="h-2 rounded-full bg-white/[.07]">
                    <span
                      className="block h-2 rounded-full bg-gradient-to-r from-accent to-teal"
                      style={{ width: `${(agent.violations / max) * 100}%` }}
                    />
                  </span>
                  <span className="text-right text-xs tabular-nums text-muted">
                    {agent.violations}
                  </span>
                </button>
              ))}
          </div>
        ) : (
          <div className="flex items-center gap-2 py-5 text-xs text-muted">
            <Bot size={15} />
            Agent aggregates will appear when violations are recorded.
          </div>
        )}
      </GlassPanel>
      <p className="text-[11px] leading-5 text-muted">
        Current backend aggregate includes only agent_id and violations. Calls, violation rate,
        campaigns, top rule and NEEDS_REVIEW counts are not exposed and are shown as unavailable in
        the table.
      </p>
    </div>
  )
}
