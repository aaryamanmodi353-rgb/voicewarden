import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Rule } from '@/api/schemas'
import { shortRuleName } from '@/lib/rules'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { EmptyState } from '@/components/data/EmptyState'

const severityColors = {
  LOW: '#d4a860',
  MEDIUM: '#b87943',
  HIGH: '#a96338',
  CRITICAL: '#b94d56',
}
export function RuleBreakdown({
  counts,
  rules,
}: {
  counts: Record<string, number>
  rules: Rule[]
}) {
  const data = rules
    .map((rule) => ({
      id: rule.id,
      name: shortRuleName(rule.id),
      LOW: counts[`${rule.id}:LOW`] ?? 0,
      MEDIUM: counts[`${rule.id}:MEDIUM`] ?? 0,
      HIGH: counts[`${rule.id}:HIGH`] ?? 0,
      CRITICAL: counts[`${rule.id}:CRITICAL`] ?? 0,
    }))
    .filter((row) => row.LOW + row.MEDIUM + row.HIGH + row.CRITICAL > 0)
    .sort(
      (a, b) => b.LOW + b.MEDIUM + b.HIGH + b.CRITICAL - (a.LOW + a.MEDIUM + a.HIGH + a.CRITICAL),
    )
  return (
    <GlassPanel
      title="Violations by invariant"
      description="Persisted violation counts by severity"
    >
      {data.length ? (
        <div
          className="rule-breakdown-chart h-[310px]"
          role="img"
          aria-label="Stacked bar chart of violations by invariant and severity"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data}
              layout="vertical"
              margin={{ left: 6, right: 12, top: 4, bottom: 4 }}
            >
              <CartesianGrid stroke="rgba(148,163,184,.10)" horizontal={false} />
              <XAxis
                type="number"
                stroke="rgba(148,163,184,.55)"
                tick={{ fontSize: 10 }}
                allowDecimals={false}
              />
              <YAxis
                type="category"
                dataKey="id"
                stroke="rgba(148,163,184,.55)"
                tick={{ fontSize: 10 }}
                width={72}
              />
              <Tooltip
                contentStyle={{
                  background: 'rgb(var(--surface-strong))',
                  border: '1px solid rgba(148,163,184,.2)',
                  borderRadius: 10,
                  color: 'rgb(var(--ink))',
                }}
                formatter={(value, name) => [value, name]}
                labelFormatter={(label) => `${label} · ${shortRuleName(String(label))}`}
              />
              {Object.entries(severityColors).map(([severity, fill]) => (
                <Bar
                  key={severity}
                  dataKey={severity}
                  stackId="severity"
                  fill={fill}
                  radius={[0, 2, 2, 0]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <EmptyState
          title="No violations recorded"
          description="The policy rule count endpoint has no persisted violation rows yet."
        />
      )}
    </GlassPanel>
  )
}
