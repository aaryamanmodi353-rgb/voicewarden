import { useState } from 'react'
import { RefreshCw, ShieldCheck } from 'lucide-react'
import { usePolicy, usePolicyRules, useReloadPolicy } from '@/api/queries'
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
import { HashText } from '@/components/data/HashText'
import { SeverityBadge } from '@/components/data/SeverityBadge'
import { toast } from '@/components/ui/Toast'

export function PolicyPage() {
  const policy = usePolicy()
  const rules = usePolicyRules()
  const reload = useReloadPolicy()
  const [confirm, setConfirm] = useState(false)
  const doReload = async () => {
    try {
      const result = await reload.mutateAsync()
      toast({
        kind: 'success',
        title: 'Policy reloaded',
        description: `Active version: ${result.policy_version}.`,
      })
      setConfirm(false)
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Policy reload failed',
        description: error instanceof Error ? error.message : 'Retry the action.',
      })
    }
  }
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Policy controls"
        title="Active policy"
        description="Inspect the currently loaded invariant rules and atomically reload the policy file."
        action={
          <Button variant="primary" disabled={reload.isPending} onClick={() => setConfirm(true)}>
            <RefreshCw size={14} />
            {reload.isPending ? 'Reloading…' : 'Reload policy'}
          </Button>
        }
      />
      <Dialog open={confirm} onOpenChange={setConfirm}>
        <DialogContent>
          <DialogTitle className="text-base font-semibold">Reload active policy?</DialogTitle>
          <DialogDescription className="mt-2 text-xs leading-5 text-muted">
            The backend validates the updated policy and activates it atomically. In-flight calls
            are not dropped; each verdict records the policy hash it was judged under.
          </DialogDescription>
          <div className="mt-5 flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setConfirm(false)}>
              Cancel
            </Button>
            <Button variant="primary" disabled={reload.isPending} onClick={() => void doReload()}>
              <ShieldCheck size={14} />
              Confirm reload
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      {policy.isError && <ErrorState error={policy.error} onRetry={() => void policy.refetch()} />}
      {rules.isError && <ErrorState error={rules.error} onRetry={() => void rules.refetch()} />}
      {policy.isLoading ? (
        <LoadingState rows={2} />
      ) : (
        policy.data && (
          <div className="glass grid gap-4 rounded-card p-5 sm:grid-cols-2">
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted">Active version</p>
              <p className="mono mt-1 text-lg text-ink">{policy.data.version}</p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted">Content hash</p>
              <HashText value={policy.data.policy_hash} />
            </div>
            <div className="rounded-control border border-line/10 bg-black/[.04] p-3 text-xs leading-5 text-muted sm:col-span-2">
              In-flight calls are not dropped; each verdict records the policy hash it was judged
              under.
            </div>
          </div>
        )
      )}
      <GlassPanel
        title="Invariant rules"
        description="Read-only active rule identifiers, types, severity and policy parameters"
      >
        {rules.isLoading ? (
          <LoadingState rows={4} />
        ) : (
          <div className="space-y-2">
            {(rules.data?.rules ?? []).map((rule) => (
              <details
                key={rule.id}
                className="rounded-control border border-line/10 bg-black/[.035] p-3"
              >
                <summary className="flex cursor-pointer list-none flex-wrap items-center gap-2 text-xs">
                  <span className="mono font-semibold text-ink">{rule.id}</span>
                  <Badge>{rule.type}</Badge>
                  <SeverityBadge severity={rule.severity} />
                  <span className="ml-auto text-muted">
                    {rule.enabled ? 'Enabled' : 'Disabled'}
                  </span>
                </summary>
                <pre className="scrollbar-subtle mt-3 max-h-80 overflow-auto rounded-md bg-black/10 p-3 text-[11px] leading-5 text-ink">
                  {JSON.stringify(rule.params, null, 2)}
                </pre>
              </details>
            ))}
          </div>
        )}
      </GlassPanel>
      <p className="text-[11px] leading-5 text-muted">
        The policy endpoint returns version and hash but not a loaded-at timestamp. It is omitted
        until the backend exposes it.
      </p>
    </div>
  )
}
