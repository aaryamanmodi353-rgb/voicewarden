import { useState } from 'react'
import { Link2, Search, ShieldCheck } from 'lucide-react'
import { useLedgerVerify, useReceipt, useVerifyLedger } from '@/api/queries'
import { Button, Input, Badge } from '@/components/ui/primitives'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { ErrorState } from '@/components/data/ErrorState'
import { LoadingState } from '@/components/data/LoadingState'
import { HashText } from '@/components/data/HashText'
import { RelativeTime } from '@/components/data/RelativeTime'
import { ChainVisualizer } from './ChainVisualizer'
import { toast } from '@/components/ui/Toast'

export function LedgerPage() {
  const initial = useLedgerVerify()
  const verify = useVerifyLedger()
  const [id, setId] = useState('')
  const [lookup, setLookup] = useState('')
  const receipt = useReceipt(lookup)
  const verifyNow = async () => {
    try {
      const result = await verify.mutateAsync()
      toast({
        kind: result.valid ? 'success' : 'error',
        title: result.valid ? 'Ledger verified' : 'Ledger integrity failure',
        description: `${result.entries_checked} entries checked.`,
      })
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Verification failed',
        description: error instanceof Error ? error.message : 'Retry verification.',
      })
    }
  }
  const findReceipt = (event: React.FormEvent) => {
    event.preventDefault()
    setLookup(id.trim())
  }
  const check = verify.data ?? initial.data
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Evidence integrity"
        title="Audit ledger"
        description="Verify the hash-chained verdict record and look up an immutable receipt by verdict ID."
        action={
          <Button variant="primary" disabled={verify.isPending} onClick={() => void verifyNow()}>
            <ShieldCheck size={14} />
            {verify.isPending ? 'Verifying…' : 'Verify chain'}
          </Button>
        }
      />
      {initial.isError && (
        <ErrorState error={initial.error} onRetry={() => void initial.refetch()} />
      )}
      {verify.isError && <ErrorState error={verify.error} onRetry={() => void verifyNow()} />}
      {check ? (
        <div
          className={`glass flex flex-wrap items-center gap-4 rounded-card border p-5 ${check.valid ? 'border-teal/25' : 'border-rose/35 bg-rose/[.05]'}`}
        >
          <span
            className={`rounded-xl p-3 ${check.valid ? 'bg-teal/10 text-teal' : 'bg-rose/10 text-rose'}`}
          >
            <Link2 size={20} />
          </span>
          <div>
            <p className="text-lg font-semibold text-ink">
              {check.valid ? 'Ledger verified' : 'Ledger chain broken'}
            </p>
            <p className="mt-1 text-xs text-muted">
              {check.entries_checked.toLocaleString()} entries checked across the persisted chain.
            </p>
          </div>
          {!check.valid && (
            <Badge tone="rose">First broken index: {check.first_broken_index ?? 'unknown'}</Badge>
          )}
          <Button
            variant="secondary"
            size="sm"
            className="ml-auto"
            disabled={verify.isPending}
            onClick={() => void verifyNow()}
          >
            Verify again
          </Button>
        </div>
      ) : initial.isLoading ? (
        <LoadingState rows={2} />
      ) : null}
      {check && (
        <ChainVisualizer
          valid={check.valid}
          firstBrokenIndex={check.first_broken_index}
          entriesChecked={check.entries_checked}
        />
      )}
      <GlassPanel
        title="Receipt lookup"
        description="Fetch a verdict receipt using its immutable verdict ID"
      >
        <form className="flex flex-wrap gap-2" onSubmit={findReceipt}>
          <Input
            className="min-w-64 flex-1"
            aria-label="Verdict ID"
            placeholder="Enter verdict ID"
            value={id}
            onChange={(event) => setId(event.target.value)}
          />
          <Button type="submit" disabled={!id.trim()}>
            <Search size={14} />
            Find receipt
          </Button>
        </form>
        {lookup && receipt.isLoading && (
          <div className="mt-4">
            <LoadingState rows={2} />
          </div>
        )}
        {receipt.isError && (
          <div className="mt-4">
            <ErrorState error={receipt.error} onRetry={() => void receipt.refetch()} />
          </div>
        )}
        {receipt.data && (
          <div className="mt-4 grid gap-3 rounded-control border border-line/15 bg-black/[.05] p-4 text-xs sm:grid-cols-2">
            <div>
              <span className="text-muted">Verdict ID</span>
              <p className="mono mt-1 break-all text-ink">{receipt.data.receipt.verdict_id}</p>
            </div>
            <div>
              <span className="text-muted">Ledger index</span>
              <p className="mt-1 text-ink">{receipt.data.receipt.index}</p>
            </div>
            <div>
              <span className="text-muted">Entry hash</span>
              <HashText value={receipt.data.receipt.hash} />
            </div>
            <div>
              <span className="text-muted">Previous hash</span>
              <HashText value={receipt.data.receipt.previous_hash} />
            </div>
            <div>
              <span className="text-muted">Policy version · hash</span>
              <p className="mono mt-1 break-all text-ink">
                {receipt.data.receipt.policy_version} · {receipt.data.receipt.policy_hash}
              </p>
            </div>
            <div>
              <span className="text-muted">Recorded</span>
              <p className="mt-1 text-ink">
                <RelativeTime value={receipt.data.receipt.timestamp} />
              </p>
            </div>
          </div>
        )}
      </GlassPanel>
      <p className="text-[11px] leading-5 text-muted">
        The backend exposes full verification and per-verdict receipt lookup. It does not expose the
        ordered ledger entries, head hash, or expected/actual hashes for a broken block, so
        individual chain blocks cannot be drawn.
      </p>
    </div>
  )
}
