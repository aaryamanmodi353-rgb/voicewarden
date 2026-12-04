import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useViolations } from '@/api/queries'
import { ErrorState } from '@/components/data/ErrorState'
import { GlassPanel } from '@/components/glass/GlassPanel'

const MINUTE = 60_000
const REFRESH_INTERVAL = 30_000
const WINDOW_MINUTES = 30

function createTimeline(rows: { evaluated_at?: string }[]) {
  const timestamps = rows
    .flatMap((row) => (row.evaluated_at ? [Date.parse(row.evaluated_at)] : []))
    .filter(Number.isFinite)
    .sort((a, b) => a - b)

  if (!timestamps.length) return { data: [], range: 0 }

  const range = timestamps[timestamps.length - 1] - timestamps[0]
  const bucketSize = Math.max(MINUTE, Math.ceil(range / (11 * MINUTE)) * MINUTE)
  const firstBucket = Math.floor(timestamps[0] / bucketSize) * bucketSize
  const lastBucket = Math.floor(timestamps[timestamps.length - 1] / bucketSize) * bucketSize
  const counts = new Map<number, number>()

  for (const timestamp of timestamps) {
    const bucket = Math.floor(timestamp / bucketSize) * bucketSize
    counts.set(bucket, (counts.get(bucket) ?? 0) + 1)
  }

  const data = []
  for (let time = firstBucket; time <= lastBucket; time += bucketSize) {
    data.push({ time, count: counts.get(time) ?? 0 })
  }

  return { data, range }
}

function formatTick(value: number, range: number) {
  const date = new Date(value)
  return range >= 24 * 60 * MINUTE
    ? date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
    : date.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
}

export function ViolationsTimeline() {
  const minute = Math.floor(Date.now() / MINUTE)
  const since = new Date((minute - WINDOW_MINUTES) * MINUTE).toISOString()
  const violations = useViolations({ since, limit: 500 }, { refetchInterval: REFRESH_INTERVAL })
  const { data, range } = createTimeline(violations.data?.items ?? [])

  return (
    <GlassPanel
      title="Violations over time"
      description="Persisted violation counts grouped by evaluation time."
    >
      {violations.isError && violations.error ? (
        <ErrorState error={violations.error} onRetry={() => void violations.refetch()} />
      ) : violations.isLoading ? (
        <div className="timeline-empty-state flex items-center justify-center rounded-control border border-dashed border-line/20 px-6 text-center text-xs text-muted">
          Loading violation history…
        </div>
      ) : data.length ? (
        <div
          className="timeline-empty-state h-[280px] rounded-control border border-dashed border-line/20 p-3"
          role="img"
          aria-label="Persisted violation count over time"
        >
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ left: 0, right: 10, top: 8, bottom: 0 }}>
              <defs>
                <linearGradient id="violationTimelineFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#b94d56" stopOpacity={0.24} />
                  <stop offset="100%" stopColor="#b94d56" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="rgba(70,97,95,.14)" vertical={false} />
              <XAxis
                dataKey="time"
                type="number"
                scale="time"
                domain={['dataMin', 'dataMax']}
                stroke="rgba(70,97,95,.55)"
                tick={{ fontSize: 10 }}
                tickFormatter={(value) => formatTick(Number(value), range)}
                minTickGap={28}
              />
              <YAxis
                allowDecimals={false}
                domain={[0, 'auto']}
                stroke="rgba(70,97,95,.55)"
                tick={{ fontSize: 10 }}
                width={34}
              />
              <Tooltip
                contentStyle={{
                  background: 'rgb(var(--surface-strong))',
                  border: '1px solid rgba(70,97,95,.2)',
                  borderRadius: 10,
                  color: 'rgb(var(--ink))',
                }}
                labelFormatter={(value) => new Date(Number(value)).toLocaleString()}
                formatter={(value) => [Number(value), 'Violations']}
              />
              <Area
                type="monotone"
                dataKey="count"
                stroke="#b94d56"
                strokeWidth={2.5}
                fill="url(#violationTimelineFill)"
                dot={{ r: 3, fill: '#b94d56', stroke: '#fff', strokeWidth: 1.5 }}
                activeDot={{ r: 5 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="timeline-empty-state flex min-h-56 flex-col items-center justify-center rounded-control border border-dashed border-line/20 px-6 text-center">
          <p className="text-sm font-medium text-ink">No timestamped violations available</p>
          <p className="mt-2 max-w-md text-xs leading-5 text-muted">
            The time series will appear when the backend has persisted violations with evaluation
            times.
          </p>
        </div>
      )}
    </GlassPanel>
  )
}
