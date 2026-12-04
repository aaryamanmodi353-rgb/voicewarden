import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/primitives'

export function ConfidenceBar({
  value,
  interval,
  slo = 0.95,
  label = 'Recall',
}: {
  value: number
  interval: [number, number]
  slo?: number
  label?: string
}) {
  const pct = (number: number) => `${Math.max(0, Math.min(1, number)) * 100}%`
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div
          className="group min-w-28 cursor-help"
          aria-label={`${label} ${(value * 100).toFixed(1)} percent, Wilson interval ${(interval[0] * 100).toFixed(1)} to ${(interval[1] * 100).toFixed(1)} percent`}
        >
          <div className="relative h-2 overflow-visible rounded-full bg-white/10">
            <div
              className="absolute top-0 h-2 rounded-full bg-accent/20"
              style={{ left: pct(interval[0]), width: pct(interval[1] - interval[0]) }}
            />
            <div
              className="absolute top-[-3px] h-3.5 w-0.5 bg-amber"
              style={{ left: pct(slo) }}
              aria-hidden="true"
            />
            <div
              className="absolute top-[-2px] h-3 w-3 -translate-x-1/2 rounded-full border-2 border-panel bg-accent"
              style={{ left: pct(value) }}
            />
          </div>
          <div className="mt-1.5 flex justify-between text-[10px] text-muted">
            <span>{(value * 100).toFixed(1)}%</span>
            <span>SLO {(slo * 100).toFixed(0)}%</span>
          </div>
        </div>
      </TooltipTrigger>
      <TooltipContent>
        Wilson 95% interval {(interval[0] * 100).toFixed(1)}–{(interval[1] * 100).toFixed(1)}%
      </TooltipContent>
    </Tooltip>
  )
}
