import { useState } from 'react'
import { Activity, AudioLines, Play, TriangleAlert } from 'lucide-react'
import { useCanaryStatus, useRunCanary } from '@/api/queries'
import {
  Button,
  Badge,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/primitives'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { ErrorState } from '@/components/data/ErrorState'
import { LoadingState } from '@/components/data/LoadingState'
import { ConfidenceBar } from '@/components/data/ConfidenceBar'
import { RuleChip } from '@/components/data/RuleChip'
import { toast } from '@/components/ui/Toast'

export function CanaryLabPage() {
  const status = useCanaryStatus()
  const run = useRunCanary()
  const [confirm, setConfirm] = useState(false)
  const [missed, setMissed] = useState<string[]>([])
  const rows = Object.entries(status.data?.rules ?? {})
  const runBatch = async () => {
    try {
      const result = await run.mutateAsync()
      setMissed(result.results.filter((row) => !row.passed).map((row) => row.expected_rule))
      toast({
        kind: 'success',
        title: 'Canary batch complete',
        description: `${result.results.length} injected checks recorded.`,
      })
      setConfirm(false)
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Canary batch failed',
        description: error instanceof Error ? error.message : 'Retry the batch.',
      })
    }
  }
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Live quality"
        title="Canary lab"
        description="Known violations are injected into the live evaluation pipeline; recall and Wilson 95% confidence intervals are measured from returned canary results."
        action={
          <Button variant="primary" disabled={run.isPending} onClick={() => setConfirm(true)}>
            <Play size={14} />
            {run.isPending ? 'Running batch…' : 'Run canary batch now'}
          </Button>
        }
      />
      <Dialog open={confirm} onOpenChange={setConfirm}>
        <DialogContent>
          <DialogTitle className="text-base font-semibold">Run a canary batch?</DialogTitle>
          <DialogDescription className="mt-2 text-xs leading-5 text-muted">
            This evaluates one injected known violation per configured invariant and records the
            results for live recall.
          </DialogDescription>
          <div className="mt-5 flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setConfirm(false)}>
              Cancel
            </Button>
            <Button variant="primary" disabled={run.isPending} onClick={() => void runBatch()}>
              <Play size={14} />
              Confirm run
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      <div className="glass flex items-start gap-3 rounded-card border-accent/20 p-4">
        <span className="rounded-lg bg-accent/10 p-2 text-accent">
          <AudioLines size={16} />
        </span>
        <p className="text-xs leading-5 text-muted">
          Canaries are known violations injected into real traffic; recall here is measured live,
          not offline. The backend status response does not expose the configured SLO; the marker
          uses the challenge default of 95%.
        </p>
      </div>
      {status.isError ? (
        <ErrorState error={status.error} onRetry={() => void status.refetch()} />
      ) : status.isLoading ? (
        <LoadingState rows={6} />
      ) : (
        <GlassPanel
          title="Recall by invariant"
          description="Correct detections, total injected samples, and Wilson interval"
        >
          {rows.length ? (
            <div className="divide-y divide-line/10">
              {rows.map(([id, item]) => {
                const alert = status.data?.drift_alerts.includes(id) ?? false
                return (
                  <div
                    key={id}
                    className="grid gap-3 py-4 first:pt-0 last:pb-0 md:grid-cols-[130px_1fr_170px_110px]"
                  >
                    <div className="flex items-center gap-2">
                      <RuleChip id={id} />
                      {alert && (
                        <TriangleAlert size={14} className="text-rose" aria-label="Drift alert" />
                      )}
                    </div>
                    <div className="self-center">
                      <ConfidenceBar value={item.recall} interval={item.ci95} slo={0.95} />
                    </div>
                    <p className="self-center text-xs text-muted">
                      {item.correct} detected / {item.total} injected
                    </p>
                    <div className="self-center">
                      {item.total === 0 ? (
                        <Badge>Awaiting samples</Badge>
                      ) : alert ? (
                        <Badge tone="rose">Drift</Badge>
                      ) : item.recall < 0.95 ? (
                        <Badge tone="amber">At risk</Badge>
                      ) : (
                        <Badge tone="teal">Healthy</Badge>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="flex items-center gap-3 py-8 text-sm text-muted">
              <Activity size={16} />
              No canary records are available yet. Run a batch to begin measuring live recall.
            </div>
          )}
        </GlassPanel>
      )}
      {missed.length > 0 && (
        <GlassPanel
          title="Missed canaries"
          description="Expected invariant checks that did not fire in the last run"
        >
          <div className="flex flex-wrap gap-2">
            {missed.map((id) => (
              <Badge key={id} tone="rose">
                {id}
              </Badge>
            ))}
          </div>
        </GlassPanel>
      )}
      {run.isPending && (
        <p className="text-xs text-muted" role="status">
          The batch is being evaluated by the backend…
        </p>
      )}
    </div>
  )
}
