import type { ReactNode } from 'react'
import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react'
import { GlassCard } from '@/components/glass/GlassCard'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/primitives'

export function KpiTile({
  label,
  value,
  delta,
  help,
  series,
  icon,
}: {
  label: string
  value: string
  delta?: number
  help: string
  series?: number[]
  icon: ReactNode
}) {
  const points = series?.length
    ? series
        .map(
          (n, i) =>
            `${(i / Math.max(1, series.length - 1)) * 100},${32 - (n / Math.max(1, ...series)) * 27}`,
        )
        .join(' ')
    : ''
  return (
    <GlassCard className="kpi-tile relative min-w-0 overflow-hidden p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-muted">{label}</span>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              className="rounded p-1 text-muted hover:text-ink"
              aria-label={`About ${label}`}
            >
              {icon}
            </button>
          </TooltipTrigger>
          <TooltipContent>{help}</TooltipContent>
        </Tooltip>
      </div>
      <div className="mt-3 flex items-end justify-between gap-2">
        <div className="min-w-0">
          <div className="truncate text-2xl font-semibold tabular-nums tracking-tight text-ink">
            {value}
          </div>
          {delta !== undefined && (
            <span
              className={`mt-1 inline-flex items-center gap-0.5 text-[11px] ${delta > 0 ? 'text-teal' : delta < 0 ? 'text-rose' : 'text-muted'}`}
            >
              {delta > 0 ? (
                <ArrowUpRight size={12} />
              ) : delta < 0 ? (
                <ArrowDownRight size={12} />
              ) : (
                <Minus size={12} />
              )}
              {Math.abs(delta).toFixed(1)}% vs previous window
            </span>
          )}
        </div>
        {points && (
          <svg
            className="h-9 w-20 shrink-0 overflow-visible text-accent"
            viewBox="0 0 100 34"
            preserveAspectRatio="none"
            role="img"
            aria-label={`${label} trend sparkline`}
          >
            <polyline
              points={points}
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        )}
      </div>
    </GlassCard>
  )
}
