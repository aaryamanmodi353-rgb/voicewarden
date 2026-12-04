import { useNavigate } from 'react-router-dom'
import { ArrowUpRight, Link2 } from 'lucide-react'
import { useReceipt } from '@/api/queries'
import { HashText } from '@/components/data/HashText'
import { RelativeTime } from '@/components/data/RelativeTime'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { Button } from '@/components/ui/primitives'
import { LoadingState } from '@/components/data/LoadingState'
import { ErrorState } from '@/components/data/ErrorState'

export function ReceiptCard({ verdictId }: { verdictId: string }) {
  const receipt = useReceipt(verdictId)
  const navigate = useNavigate()
  return (
    <GlassPanel
      title="Tamper-evident receipt"
      description="Verdict hash linked to the previous ledger entry"
    >
      {receipt.isLoading ? (
        <LoadingState rows={3} />
      ) : receipt.isError ? (
        <ErrorState error={receipt.error} onRetry={() => void receipt.refetch()} />
      ) : (
        receipt.data && (
          <div className="space-y-3 text-xs">
            <div className="flex justify-between gap-3">
              <span className="text-muted">Receipt index</span>
              <span className="mono">{receipt.data.receipt.index}</span>
            </div>
            <div>
              <p className="mb-1 text-muted">Verdict hash</p>
              <HashText value={receipt.data.receipt.hash} length={18} />
            </div>
            <div>
              <p className="mb-1 text-muted">Previous hash</p>
              <HashText value={receipt.data.receipt.previous_hash} length={18} />
            </div>
            <div>
              <p className="mb-1 text-muted">Policy hash</p>
              <HashText value={receipt.data.receipt.policy_hash} length={18} />
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted">Policy version</span>
              <span className="mono">{receipt.data.receipt.policy_version}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted">Timestamp</span>
              <RelativeTime value={receipt.data.receipt.timestamp} />
            </div>
            <Button
              variant="secondary"
              size="sm"
              className="mt-1 w-full"
              onClick={() => navigate(`/ledger?receipt=${encodeURIComponent(verdictId)}`)}
            >
              <Link2 size={14} />
              Verify in ledger
              <ArrowUpRight size={13} />
            </Button>
          </div>
        )
      )}
    </GlassPanel>
  )
}
