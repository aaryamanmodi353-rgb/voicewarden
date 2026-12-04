import { Activity, HeartPulse, ServerCog } from 'lucide-react'
import { useHealth, useMetrics, useOverview, useReady } from '@/api/queries'
import { ErrorState } from '@/components/data/ErrorState'
import { KpiTile } from '@/components/data/KpiTile'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { CalibrationChart } from '@/components/charts/CalibrationChart'
import { LatencyChart } from '@/components/charts/LatencyChart'
import { Badge } from '@/components/ui/primitives'
import { latencySamples, parsePrometheus } from '@/lib/metrics'

function StatusCard({ label, value, ok }: { label: string; value: string; ok: boolean }) {
  return (
    <div className="glass flex items-center gap-3 rounded-card p-4">
      <span className={`rounded-lg p-2 ${ok ? 'bg-teal/10 text-teal' : 'bg-rose/10 text-rose'}`}>
        <HeartPulse size={17} />
      </span>
      <div>
        <p className="text-[10px] uppercase tracking-wider text-muted">{label}</p>
        <p className="mt-1 text-sm font-semibold text-ink">{value}</p>
      </div>
      <Badge className="ml-auto" tone={ok ? 'teal' : 'rose'}>
        {ok ? 'Healthy' : 'Unavailable'}
      </Badge>
    </div>
  )
}

export function SystemStatusPage() {
  const health = useHealth()
  const ready = useReady()
  const metrics = useMetrics()
  const overview = useOverview()
  const values = metrics.data ? parsePrometheus(metrics.data) : []
  const latencies = latencySamples(values)
  const throughput = values.find((value) => value.name.includes('calls_processed_total'))?.value
  const backpressure = values.find((value) => value.name.includes('429'))?.value
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Runtime health"
        title="System status"
        description="Liveness, readiness, queue depth and latency observations from the running API."
      />
      <div className="grid gap-3 md:grid-cols-2">
        <StatusCard
          label="Liveness · /healthz"
          value={health.data?.status ?? (health.isLoading ? 'Checking…' : 'Unavailable')}
          ok={health.data?.status === 'ok'}
        />
        <StatusCard
          label="Readiness · /readyz"
          value={ready.data?.status ?? (ready.isLoading ? 'Checking…' : 'Unavailable')}
          ok={ready.data?.status === 'ready'}
        />
      </div>
      {(health.isError || ready.isError || metrics.isError || overview.isError) && (
        <div className="space-y-2">
          {health.isError && (
            <ErrorState error={health.error} onRetry={() => void health.refetch()} />
          )}
          {ready.isError && <ErrorState error={ready.error} onRetry={() => void ready.refetch()} />}
          {metrics.isError && (
            <ErrorState error={metrics.error} onRetry={() => void metrics.refetch()} />
          )}
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiTile
          label="Queue depth"
          value={overview.data?.queue_depth.toLocaleString() ?? '—'}
          help="Current number of waiting calls from stats overview."
          icon={<ServerCog size={15} />}
        />
        <KpiTile
          label="Mean audit latency"
          value={overview.data ? `${overview.data.mean_latency_ms.toFixed(1)} ms` : '—'}
          help="Mean persisted verdict evaluation latency."
          icon={<Activity size={15} />}
        />
        <KpiTile
          label="Throughput counter"
          value={throughput?.toLocaleString() ?? '—'}
          help="Only shown when a matching cumulative call counter is exposed in Prometheus metrics."
          icon={<Activity size={15} />}
        />
        <KpiTile
          label="429 backpressure"
          value={backpressure?.toLocaleString() ?? '—'}
          help="The current metrics response does not expose an HTTP 429 counter."
          icon={<Activity size={15} />}
        />
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <LatencyChart samples={latencies} />
        <CalibrationChart />
      </div>
      <GlassPanel
        title="Metric coverage"
        description="Observed metric names from the current /metrics response"
      >
        <div className="flex flex-wrap gap-2">
          {values.length ? (
            values.map((sample, index) => (
              <Badge key={`${sample.name}-${index}`} className="mono">
                {sample.name}
              </Badge>
            ))
          ) : (
            <p className="py-4 text-xs text-muted">No numeric Prometheus samples are available.</p>
          )}
        </div>
      </GlassPanel>
      <p className="text-[11px] leading-5 text-muted">
        The current backend exposes a single queue depth, not per-shard depth. No HTTP 429 rate,
        throughput counter, judge calibration bins, ECE, or p50/p95/p99 histograms are currently
        present; corresponding values are left unavailable.
      </p>
    </div>
  )
}
