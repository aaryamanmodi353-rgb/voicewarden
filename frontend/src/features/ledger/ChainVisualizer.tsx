import { Badge } from '@/components/ui/primitives'
import { HashText } from '@/components/data/HashText'

export function ChainVisualizer({
  valid,
  firstBrokenIndex,
  entriesChecked,
}: {
  valid: boolean
  firstBrokenIndex: number | null
  entriesChecked: number
}) {
  return (
    <div className="solid-glass overflow-hidden rounded-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-ink">Hash chain verification</h3>
          <p className="mt-1 text-xs text-muted">
            The verify endpoint returns the aggregate integrity result, not individual chain blocks.
          </p>
        </div>
        <Badge tone={valid ? 'teal' : 'rose'}>{valid ? 'Verified' : 'Broken'}</Badge>
      </div>
      <div className="flex items-center gap-2 overflow-x-auto pb-2">
        <div className="shrink-0 rounded-control border border-line/20 bg-white/[.04] px-4 py-3">
          <p className="mono text-[10px] text-muted">0 → {Math.max(0, entriesChecked - 1)}</p>
          <p className="mt-1 text-xs font-semibold text-ink">
            {entriesChecked.toLocaleString()} entries checked
          </p>
        </div>
        {!valid && firstBrokenIndex !== null && (
          <div className="shrink-0 rounded-control border border-rose/35 bg-rose/[.08] px-4 py-3">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-rose">
              First broken index
            </p>
            <HashText value={String(firstBrokenIndex)} length={12} />
          </div>
        )}
      </div>
    </div>
  )
}
