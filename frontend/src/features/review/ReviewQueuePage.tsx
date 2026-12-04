import { useState } from 'react'
import { Check, ClipboardCheck, UserRound } from 'lucide-react'
import { useClaimReview, useResolveReview, useReviewList } from '@/api/queries'
import { Button, Input, Badge } from '@/components/ui/primitives'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { PageHeader } from '@/components/layout/PageHeader'
import { ErrorState } from '@/components/data/ErrorState'
import { LoadingState } from '@/components/data/LoadingState'
import { VerdictSummary } from '@/features/calls/VerdictSummary'
import { EventTimeline } from '@/features/calls/EventTimeline'
import { toast } from '@/components/ui/Toast'

export function ReviewQueuePage() {
  const query = useReviewList()
  const claim = useClaimReview()
  const resolve = useResolveReview()
  const [reviewer, setReviewer] = useState('')
  const [notes, setNotes] = useState<Record<number, string>>({})
  const items = query.data?.items ?? []
  const claimItem = async (id: number) => {
    try {
      await claim.mutateAsync({ id, reviewer: reviewer.trim() })
      toast({
        kind: 'success',
        title: 'Review claimed',
        description: `Item ${id} is assigned to ${reviewer.trim()}.`,
      })
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Could not claim review',
        description: error instanceof Error ? error.message : 'Retry the action.',
      })
    }
  }
  const resolveItem = async (id: number, label: 'PASS' | 'VIOLATION') => {
    try {
      await resolve.mutateAsync({ id, label, note: notes[id]?.trim() || undefined })
      toast({
        kind: 'success',
        title: 'Review resolved',
        description: `Ground truth label recorded: ${label}.`,
      })
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Could not resolve review',
        description: error instanceof Error ? error.message : 'Retry the action.',
      })
    }
  }
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Human-in-the-loop"
        title="Review queue"
        description="Claim Tier-3 verdicts and record a binary ground-truth label with an optional note."
      />
      <div className="glass flex flex-wrap items-center gap-3 rounded-card p-3">
        <UserRound size={15} className="text-muted" />
        <label htmlFor="reviewer" className="text-xs text-muted">
          Reviewer identity
        </label>
        <Input
          id="reviewer"
          className="max-w-xs"
          placeholder="Your name or reviewer ID"
          value={reviewer}
          onChange={(event) => setReviewer(event.target.value)}
        />
        <Badge>{items.length} open or claimed</Badge>
      </div>
      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.isLoading ? (
        <LoadingState rows={5} />
      ) : items.length === 0 ? (
        <GlassPanel
          title="Queue clear"
          description="No open or claimed review items were returned by the backend."
        >
          <div className="flex items-center gap-2 py-5 text-sm text-muted">
            <ClipboardCheck size={17} />
            New Tier-3 items will appear here.
          </div>
        </GlassPanel>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <GlassPanel
              key={item.review_id}
              title={`Review ${item.review_id}`}
              description={`Queue state: ${item.state}${item.claimed_by ? ` · claimed by ${item.claimed_by}` : ''}`}
              action={
                <Badge tone={item.state === 'CLAIMED' ? 'amber' : 'neutral'}>{item.state}</Badge>
              }
            >
              <div className="grid items-start gap-4 xl:grid-cols-[1fr_300px]">
                <div className="space-y-3">
                  <VerdictSummary verdict={item.verdict} />
                  <EventTimeline violations={item.verdict.violations} />
                </div>
                <div className="space-y-3 rounded-control border border-line/10 bg-black/[.05] p-3">
                  <p className="text-xs font-semibold text-ink">Resolution</p>
                  {item.state !== 'CLAIMED' ? (
                    <Button
                      className="w-full"
                      disabled={!reviewer.trim() || claim.isPending}
                      onClick={() => void claimItem(item.review_id)}
                    >
                      <UserRound size={14} />
                      Claim review
                    </Button>
                  ) : (
                    <>
                      <Input
                        aria-label={`Resolution note for review ${item.review_id}`}
                        placeholder="Optional note"
                        value={notes[item.review_id] ?? ''}
                        onChange={(event) =>
                          setNotes((current) => ({
                            ...current,
                            [item.review_id]: event.target.value,
                          }))
                        }
                      />
                      <p className="text-[10px] leading-4 text-muted">
                        Choose the ground-truth label. The API does not expose a separate
                        explanation for why this call was escalated.
                      </p>
                      <Button
                        className="w-full"
                        variant="primary"
                        disabled={resolve.isPending}
                        onClick={() => void resolveItem(item.review_id, 'VIOLATION')}
                      >
                        <Check size={14} />
                        Confirm violation
                      </Button>
                      <Button
                        className="w-full"
                        variant="secondary"
                        disabled={resolve.isPending}
                        onClick={() => void resolveItem(item.review_id, 'PASS')}
                      >
                        False positive
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </GlassPanel>
          ))}
        </div>
      )}
      <p className="text-[11px] leading-5 text-muted">
        The review API returns open and claimed items only. Resolved labels, queue age, escalation
        reason and precision/calibration feedback are not available from current endpoints.
      </p>
    </div>
  )
}
