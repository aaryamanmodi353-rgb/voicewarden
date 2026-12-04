import {
  Activity,
  AudioLines,
  BadgeAlert,
  ClipboardCheck,
  ChevronRight,
  Gauge,
  Link2,
  RotateCw,
  TriangleAlert,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import {
  useAgents,
  useCanaryStatus,
  useLedgerVerify,
  useMetrics,
  useOverview,
  usePolicyRules,
  useReviewList,
  useRuleStats,
  useViolations,
} from '@/api/queries'
import { KpiTile } from '@/components/data/KpiTile'
import { ErrorState } from '@/components/data/ErrorState'
import { GlassCard } from '@/components/glass/GlassCard'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { ViolationsTimeline } from '@/components/charts/ViolationsTimeline'
import { RuleBreakdown } from '@/components/charts/RuleBreakdown'
import { LatencyChart } from '@/components/charts/LatencyChart'
import { Button, Badge } from '@/components/ui/primitives'
import { parsePrometheus, latencySamples, quantile } from '@/lib/metrics'
import { shortRuleName } from '@/lib/rules'

const OVERVIEW_REFRESH_INTERVAL = 30_000
const WINDOW_MINUTES = 30

export function OverviewPage() {
  const navigate = useNavigate()
  const overview = useOverview(OVERVIEW_REFRESH_INTERVAL)
  const ruleStats = useRuleStats(OVERVIEW_REFRESH_INTERVAL)
  const canary = useCanaryStatus(OVERVIEW_REFRESH_INTERVAL)
  const ledger = useLedgerVerify(OVERVIEW_REFRESH_INTERVAL)
  const metrics = useMetrics(OVERVIEW_REFRESH_INTERVAL)
  const agents = useAgents(OVERVIEW_REFRESH_INTERVAL)
  const reviews = useReviewList(OVERVIEW_REFRESH_INTERVAL)
  const rules = usePolicyRules(OVERVIEW_REFRESH_INTERVAL)
  const minute = Math.floor(Date.now() / 60_000)
  const since = new Date((minute - WINDOW_MINUTES) * 60_000).toISOString()
  const critical = useViolations(
    { severity: 'CRITICAL', since, limit: 8 },
    { refetchInterval: OVERVIEW_REFRESH_INTERVAL },
  )
  const onRetry = () => {
    void overview.refetch()
    void ruleStats.refetch()
    void canary.refetch()
    void ledger.refetch()
    void metrics.refetch()
  }
  if (overview.isError) return <ErrorState error={overview.error} onRetry={onRetry} />
  const verdicts = overview.data?.verdicts ?? {}
  const total = Object.values(verdicts).reduce((sum, count) => sum + count, 0)
  const violationRate = total ? ((verdicts.VIOLATION ?? 0) / total) * 100 : 0
  const recalls = Object.values(canary.data?.rules ?? {}).map((rule) => rule.recall)
  const recall = recalls.length ? Math.min(...recalls) : null
  const samples = metrics.data ? latencySamples(parsePrometheus(metrics.data)) : []
  const p99 = quantile(samples, 0.99)
  const activeRules = rules.data?.rules ?? []
  const recent = critical.data?.items ?? []
  const topAgents = [...(agents.data?.agents ?? [])]
    .sort((a, b) => b.violations - a.violations)
    .slice(0, 5)
  const drift = canary.data?.drift_alerts ?? []
  return (
    <div className="space-y-5">
      <div className="dashboard-hero">
        <PageHeader
          eyebrow="Fleet overview"
          title="Safety operations"
          description="Live visibility into invariant enforcement, canary recall, and tamper-evident audit status."
          action={
            <Button variant="secondary" size="sm" onClick={() => void onRetry()}>
              <RotateCw size={14} />
              Refresh
            </Button>
          }
        />
      </div>
      {drift.length > 0 && (
        <div
          role="alert"
          className="glass flex flex-wrap items-center justify-between gap-3 rounded-card border-rose/35 bg-rose/[.07] p-4"
        >
          <div className="flex items-start gap-3">
            <span className="rounded-lg bg-rose/15 p-2 text-rose">
              <TriangleAlert size={17} />
            </span>
            <div>
              <p className="text-sm font-semibold text-rose">Canary drift detected</p>
              <p className="mt-1 text-xs text-muted">
                Wilson upper bound falls below the configured SLO for {drift.join(', ')}.
              </p>
            </div>
          </div>
          <Button size="sm" variant="danger" onClick={() => navigate('/canary')}>
            Review canaries
          </Button>
        </div>
      )}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 2xl:grid-cols-6">
        <KpiTile
          label="Calls audited · all time"
          value={total.toLocaleString()}
          help="Total terminal verdicts currently persisted by the backend."
          icon={<Activity size={15} />}
        />
        <KpiTile
          label="Violation rate"
          value={`${violationRate.toFixed(1)}%`}
          help="Persisted VIOLATION verdicts divided by all terminal verdicts."
          icon={<BadgeAlert size={15} />}
        />
        <KpiTile
          label="Review backlog"
          value={reviews.data?.items.length.toLocaleString() ?? '—'}
          help="Open and claimed Tier-3 review items returned by the review endpoint."
          icon={<ClipboardCheck size={15} />}
        />
        <KpiTile
          label="Minimum canary recall"
          value={recall === null ? '—' : `${(recall * 100).toFixed(1)}%`}
          help="Lowest recall point estimate among rules with live canary samples."
          icon={<AudioLines size={15} />}
        />
        <KpiTile
          label="Audit latency · p99"
          value={p99 === null ? '—' : `${p99.toFixed(1)} ms`}
          help="99th percentile of retained in-process audit latency samples from /metrics."
          icon={<Gauge size={15} />}
        />
        <KpiTile
          label="Ledger integrity"
          value={ledger.data ? (ledger.data.valid ? 'Verified' : 'Broken') : '—'}
          help="Full hash-chain verification result from the backend."
          icon={<Link2 size={15} />}
        />
      </div>
      {metrics.isError && metrics.error && (
        <ErrorState error={metrics.error} onRetry={() => void metrics.refetch()} />
      )}
      {ruleStats.isError && ruleStats.error && (
        <ErrorState error={ruleStats.error} onRetry={() => void ruleStats.refetch()} />
      )}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-[1.2fr_1fr]">
        <ViolationsTimeline />
        <RuleBreakdown counts={ruleStats.data?.counts ?? {}} rules={activeRules} />
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <GlassPanel title="Top offending agents" description="Ranked by persisted violation count">
          {agents.isError ? (
            <ErrorState error={agents.error} onRetry={() => void agents.refetch()} />
          ) : topAgents.length ? (
            <div className="space-y-2">
              {topAgents.map((agent, index) => {
                const max = Math.max(1, ...topAgents.map((row) => row.violations))
                return (
                  <button
                    type="button"
                    key={agent.agent_id}
                    onClick={() =>
                      navigate(`/violations?agent=${encodeURIComponent(agent.agent_id)}`)
                    }
                    className="group grid w-full grid-cols-[26px_1fr_auto] items-center gap-3 rounded-control px-2 py-2 text-left hover:bg-white/[.04]"
                  >
                    <span className="mono text-[10px] text-muted">0{index + 1}</span>
                    <div className="min-w-0">
                      <div className="mb-1 flex items-center justify-between gap-3">
                        <span className="mono truncate text-xs text-ink">{agent.agent_id}</span>
                        <span className="text-xs tabular-nums text-muted">{agent.violations}</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-white/[.07]">
                        <div
                          className="h-1.5 rounded-full bg-gradient-to-r from-accent to-teal"
                          style={{ width: `${(agent.violations / max) * 100}%` }}
                        />
                      </div>
                    </div>
                    <span className="text-[10px] text-muted group-hover:text-ink">Violations</span>
                  </button>
                )
              })}
            </div>
          ) : (
            <p className="py-8 text-center text-xs text-muted">
              No agent violations are available yet.
            </p>
          )}
        </GlassPanel>
        <GlassPanel
          title="Critical violation rows"
          description="Critical rows in the current cursor result; detection time and reverse ordering are not exposed"
          action={
            <Button
              size="sm"
              variant="ghost"
              onClick={() => navigate('/violations?severity=CRITICAL')}
            >
              View all
            </Button>
          }
        >
          {critical.isError ? (
            <ErrorState error={critical.error} onRetry={() => void critical.refetch()} />
          ) : recent.length ? (
            <div className="space-y-2">
              {recent.slice(0, 6).map((row) => (
                <button
                  type="button"
                  key={row.id}
                  onClick={() => navigate(`/calls/${encodeURIComponent(row.call_id)}`)}
                  className="group flex w-full items-stretch gap-3 rounded-control border border-line/70 bg-[rgb(var(--panel))] px-3 py-2.5 text-left transition-colors hover:border-rose/35 hover:bg-rose/[.025] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70"
                >
                  <span className="my-0.5 w-1 shrink-0 self-stretch rounded-full bg-rose/65 transition-colors group-hover:bg-rose" />
                  <div className="min-w-0 flex-1">
                    <div className="flex min-w-0 items-center gap-2">
                      <span className="mono shrink-0 text-[10px] font-semibold tracking-wide text-teal">
                        {row.payload.rule_id}
                      </span>
                      <span className="truncate text-[11px] font-medium text-ink">
                        {shortRuleName(row.payload.rule_id)}
                      </span>
                      <span className="ml-auto inline-flex shrink-0 items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[.1em] text-rose">
                        <span className="h-1.5 w-1.5 rounded-full bg-rose" />
                        {row.payload.severity}
                      </span>
                    </div>
                    <p className="mt-1 line-clamp-2 text-xs leading-5 text-muted">
                      {row.payload.message}
                    </p>
                    <span
                      className="mono mt-1.5 block truncate text-[10px] text-muted/80"
                      title={row.call_id}
                    >
                      {row.call_id}
                    </span>
                  </div>
                  <ChevronRight
                    size={15}
                    aria-hidden="true"
                    className="mt-0.5 shrink-0 text-muted/40 transition group-hover:translate-x-0.5 group-hover:text-rose"
                  />
                </button>
              ))}
            </div>
          ) : (
            <p className="py-8 text-center text-xs text-muted">
              No critical violations are on this page.
            </p>
          )}
        </GlassPanel>
      </div>
      <LatencyChart samples={samples} />
      <GlassCard
        variant="inset"
        className="flex flex-wrap items-center justify-between gap-3 p-3.5"
      >
        <p className="text-xs text-muted">
          The chart groups violations by their persisted evaluation time. The API does not provide
          a 24-hour time series or per-agent call counts; metrics use only returned backend values.
        </p>
        <Badge tone="neutral">{activeRules.length} active rule records · deltas unavailable</Badge>
      </GlassCard>
    </div>
  )
}
