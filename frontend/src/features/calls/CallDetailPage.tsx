import { useParams } from 'react-router-dom'
import { ChevronLeft, PhoneCall } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useCallVerdict } from '@/api/queries'
import { ErrorState } from '@/components/data/ErrorState'
import { LoadingState } from '@/components/data/LoadingState'
import { PageHeader } from '@/components/layout/PageHeader'
import { HashText } from '@/components/data/HashText'
import { VerdictBadge } from '@/components/data/VerdictBadge'
import { EventTimeline } from './EventTimeline'
import { ReceiptCard } from './ReceiptCard'
import { ShrinkPanel } from './ShrinkPanel'
import { VerdictSummary } from './VerdictSummary'

export function CallDetailPage() {
  const { callId = '' } = useParams()
  const query = useCallVerdict(callId)
  if (query.isLoading) return <LoadingState rows={7} />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />
  if (!query.data) return null
  const { verdict } = query.data
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Call investigation"
        title="Call detail"
        description="Immutable verdict, policy hash, evidence excerpts, receipt, and a minimized counterexample."
        action={
          <>
            <Link
              to="/violations"
              className="inline-flex h-9 items-center gap-2 rounded-control border border-line/20 px-3 text-xs text-muted hover:text-ink"
            >
              <ChevronLeft size={14} />
              Violations
            </Link>
            <VerdictBadge status={verdict.status} />
          </>
        }
      />
      <div className="glass flex flex-wrap items-center gap-3 rounded-card p-3">
        <span className="rounded-lg bg-accent/10 p-2 text-accent">
          <PhoneCall size={16} />
        </span>
        <div className="min-w-0">
          <p className="text-[10px] uppercase tracking-wider text-muted">Call ID</p>
          <HashText value={verdict.call_id} length={24} />
        </div>
        <div className="ml-auto text-right">
          <p className="text-[10px] uppercase tracking-wider text-muted">Verdict ID</p>
          <HashText value={verdict.verdict_id} length={18} />
        </div>
      </div>
      <div className="grid grid-cols-1 items-start gap-4 2xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-4">
          <EventTimeline violations={verdict.violations} />
          <ShrinkPanel callId={callId} violations={verdict.violations} />
        </div>
        <aside className="space-y-4">
          <VerdictSummary verdict={verdict} />
          <ReceiptCard verdictId={verdict.verdict_id} />
        </aside>
      </div>
    </div>
  )
}
