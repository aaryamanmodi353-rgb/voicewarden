import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { quantile } from '@/lib/metrics'
import { GlassPanel } from '@/components/glass/GlassPanel'

export function LatencyChart({ samples }: { samples: number[] }) {
  const data = [
    { percentile: 'p50', latency: quantile(samples, 0.5) },
    { percentile: 'p95', latency: quantile(samples, 0.95) },
    { percentile: 'p99', latency: quantile(samples, 0.99) },
  ].filter((row): row is { percentile: string; latency: number } => row.latency !== null)
  return (
    <GlassPanel
      title="Audit latency"
      description="Observed in-process audit samples · milliseconds"
    >
      {data.length ? (
        <div className="h-56" role="img" aria-label="Audit latency p50, p95, and p99">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ left: 0, right: 14, top: 8, bottom: 0 }}>
              <CartesianGrid stroke="rgba(148,163,184,.10)" vertical={false} />
              <XAxis dataKey="percentile" stroke="rgba(148,163,184,.55)" tick={{ fontSize: 11 }} />
              <YAxis stroke="rgba(148,163,184,.55)" tick={{ fontSize: 10 }} width={42} />
              <Tooltip
                contentStyle={{
                  background: 'rgb(var(--surface-strong))',
                  border: '1px solid rgba(148,163,184,.2)',
                  borderRadius: 10,
                  color: 'rgb(var(--ink))',
                }}
                formatter={(value) => [`${Number(value).toFixed(2)} ms`, 'latency']}
              />
              <Line
                type="monotone"
                dataKey="latency"
                stroke="#f97316"
                strokeWidth={2.5}
                dot={{ r: 4, fill: '#f97316', stroke: '#fff', strokeWidth: 2 }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="flex h-56 items-center justify-center text-xs text-muted">
          Latency samples appear after completed audits.
        </div>
      )}
    </GlassPanel>
  )
}
