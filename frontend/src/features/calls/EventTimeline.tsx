import type { Violation } from '@/api/schemas'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { EmptyState } from '@/components/data/EmptyState'
import { RuleChip } from '@/components/data/RuleChip'

export function EventTimeline({ violations }: { violations: Violation[] }) {
  const events = violations
    .flatMap((violation) => violation.evidence.map((evidence) => ({ evidence, violation })))
    .sort((a, b) => a.evidence.seq - b.evidence.seq)
  return (
    <GlassPanel
      title="Evidence timeline"
      description="Sequenced evidence returned with the verdict; the backend does not expose the complete call event stream."
    >
      {events.length ? (
        <ol className="space-y-3" aria-label="Evidence events">
          {events.map(({ evidence, violation }, index) => {
            const excerpt = evidence.excerpt
            const start = Math.min(evidence.start, excerpt.length)
            const end = Math.max(start, Math.min(evidence.end, excerpt.length))
            return (
              <li
                key={`${violation.rule_id}-${evidence.seq}-${index}`}
                className="relative grid grid-cols-[58px_18px_1fr] gap-3"
              >
                <div className="pt-1 text-right">
                  <span className="mono text-[10px] text-muted">#{evidence.seq}</span>
                </div>
                <div className="relative flex justify-center">
                  <span className="mt-1.5 h-2 w-2 rounded-full bg-rose ring-4 ring-rose/10" />
                  {index < events.length - 1 && (
                    <span className="absolute top-4 h-full w-px bg-line/15" />
                  )}
                </div>
                <div className="min-w-0 rounded-control border border-line/10 bg-black/[.06] p-3">
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    <RuleChip id={violation.rule_id} />
                    <span className="text-[10px] text-muted">
                      Evidence span · speaker is not exposed
                    </span>
                  </div>
                  <p className="mono whitespace-pre-wrap break-words text-xs leading-6 text-ink">
                    {excerpt.slice(0, start)}
                    <mark className="rounded-sm bg-rose/20 text-ink">
                      {excerpt.slice(start, end)}
                    </mark>
                    {excerpt.slice(end)}
                  </p>
                </div>
              </li>
            )
          })}
        </ol>
      ) : (
        <EmptyState
          title="No evidence spans returned"
          description="This verdict has no evidence excerpts to display."
        />
      )}
      <p className="mt-4 border-t border-line/10 pt-3 text-[10px] leading-5 text-muted">
        Transcript text is rendered as escaped text only. The console never reconstructs redacted
        values or inserts backend content as HTML.
      </p>
    </GlassPanel>
  )
}
