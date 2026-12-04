import { useState } from 'react'
import { Check, Copy, Minimize2, WandSparkles } from 'lucide-react'
import type { Verdict } from '@/api/schemas'
import { useShrinkCall } from '@/api/queries'
import { useClipboard } from '@/hooks/useClipboard'
import { toast } from '@/components/ui/Toast'
import {
  Button,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/primitives'
import { GlassPanel } from '@/components/glass/GlassPanel'

export function ShrinkPanel({
  callId,
  violations,
}: {
  callId: string
  violations: Verdict['violations']
}) {
  const ids = [...new Set(violations.map((item) => item.rule_id))]
  const [ruleId, setRuleId] = useState(ids[0] ?? '')
  const [result, setResult] = useState<Awaited<
    ReturnType<ReturnType<typeof useShrinkCall>['mutateAsync']>
  > | null>(null)
  const mutation = useShrinkCall()
  const { copy, copied } = useClipboard()
  const run = async () => {
    try {
      const response = await mutation.mutateAsync({ callId, ruleId })
      setResult(response)
      toast({
        kind: 'success',
        title: 'Counterexample minimized',
        description: `${response.result.events_before} → ${response.result.events_after} events, ${(response.result.reduction_ratio * 100).toFixed(1)}% smaller`,
      })
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Shrink failed',
        description: error instanceof Error ? error.message : 'Retry the operation.',
      })
    }
  }
  const repro = result ? JSON.stringify(result.result.trace, null, 2) : ''
  return (
    <GlassPanel
      title="Counterexample shrinker"
      description="Minimize an observed violation while preserving the selected invariant"
    >
      {ids.length ? (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <Select value={ruleId} onValueChange={setRuleId}>
              <SelectTrigger aria-label="Invariant to preserve">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {ids.map((id) => (
                  <SelectItem key={id} value={id}>
                    {id}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button
              variant="primary"
              size="sm"
              disabled={mutation.isPending}
              onClick={() => void run()}
            >
              <Minimize2 size={14} />
              {mutation.isPending ? 'Minimizing…' : 'Minimize this call'}
            </Button>
          </div>
          {result && (
            <div className="mt-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-control border border-teal/20 bg-teal/[.06] p-3">
                <div>
                  <p className="text-xs font-semibold text-ink">
                    Still violates {result.result.rule_id}
                  </p>
                  <p className="mt-1 text-[11px] text-muted">
                    {result.result.events_before} original events · {result.result.events_after}{' '}
                    retained · {(result.result.reduction_ratio * 100).toFixed(1)}% reduction
                  </p>
                </div>
                <Button variant="secondary" size="sm" onClick={() => void copy(repro)}>
                  {copied ? <Check size={13} /> : <Copy size={13} />}
                  {copied ? 'Copied' : 'Copy as repro (JSON)'}
                </Button>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-control border border-line/10 bg-black/[.05] p-3">
                  <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted">
                    Original trace
                  </p>
                  <p className="text-xs leading-5 text-muted">
                    {result.result.events_before} events. The shrink endpoint does not return the
                    original event payloads, so removed rows cannot be rendered as a verbatim diff.
                  </p>
                </div>
                <div className="rounded-control border border-teal/20 bg-teal/[.035] p-3">
                  <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-teal">
                    Minimal retained trace
                  </p>
                  <pre className="scrollbar-subtle max-h-72 overflow-auto whitespace-pre-wrap break-words text-[10px] leading-5 text-ink">
                    {repro}
                  </pre>
                </div>
              </div>
            </div>
          )}
          <div className="mt-3 flex items-start gap-2 border-t border-line/10 pt-3 text-[10px] leading-5 text-muted">
            <WandSparkles size={13} className="mt-0.5 shrink-0 text-accent" />
            <p>
              The backend returns the minimal trace, event counts, and reduction ratio; it does not
              return an explanation or original trace for a line-by-line diff.
            </p>
          </div>
        </>
      ) : (
        <p className="text-xs text-muted">This call has no reported invariant to preserve.</p>
      )}
    </GlassPanel>
  )
}
