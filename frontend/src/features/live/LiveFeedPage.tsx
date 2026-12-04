import { useMemo, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ArrowUpRight, Pause, Play, Radio, Wifi, WifiOff } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useCanaryStatus, usePolicyRules, useCallVerdict } from '@/api/queries'
import type { LiveViolation, StreamState } from '@/api/sse'
import { useLiveStore } from '@/state/liveStore'
import { PageHeader } from '@/components/layout/PageHeader'
import { RuleChip } from '@/components/data/RuleChip'
import { SeverityBadge } from '@/components/data/SeverityBadge'
import { EmptyState } from '@/components/data/EmptyState'
import { GlassPanel } from '@/components/glass/GlassPanel'
import {
  Button,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  Sheet,
  SheetContent,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/primitives'
import { formatDistanceToNow } from 'date-fns'

function ConnectionBadge({ state }: { state: StreamState }) {
  const status = {
    connecting: ['amber', 'Connecting'],
    live: ['teal', 'Live'],
    reconnecting: ['amber', 'Reconnecting'],
    offline: ['rose', 'Offline'],
  }[state]
  const Icon = state === 'live' ? Wifi : state === 'offline' ? WifiOff : Radio
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${status[0] === 'teal' ? 'border-teal/25 bg-teal/10 text-teal' : status[0] === 'rose' ? 'border-rose/25 bg-rose/10 text-rose' : 'border-amber/25 bg-amber/10 text-amber'}`}
    >
      <Icon size={12} />
      {status[1]}
    </span>
  )
}

function ViolationRow({
  item,
  onOpen,
  reducedMotion,
}: {
  item: LiveViolation
  onOpen: (item: LiveViolation) => void
  reducedMotion: boolean
}) {
  return (
    <motion.button
      layout={!reducedMotion}
      initial={reducedMotion ? false : { opacity: 0, y: 5 }}
      animate={{ opacity: 1, y: 0 }}
      type="button"
      onClick={() => onOpen(item)}
      className="group grid w-full grid-cols-[1fr_auto] gap-4 border-b border-line/[.08] px-4 py-4 text-left hover:bg-white/[.035] focus-visible:bg-accent/10"
    >
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <SeverityBadge severity={item.payload.severity} />
          <RuleChip id={item.payload.rule_id} />
          <span className="mono truncate text-[10px] text-muted">{item.call_id}</span>
        </div>
        <p className="mt-2 truncate text-xs text-ink/90">
          {item.payload.evidence[0]?.excerpt ?? item.payload.message}
        </p>
        <p className="mt-1 text-[10px] text-muted">
          Agent and campaign identifiers are not included in this stream payload.
        </p>
      </div>
      <div className="flex items-center gap-3 text-right">
        <div>
          <p className="mono text-[10px] text-muted">{item.policy_version}</p>
          <p className="mt-1 text-[10px] text-muted">Event {item.id}</p>
        </div>
        <ArrowUpRight size={14} className="text-muted group-hover:text-accent" />
      </div>
    </motion.button>
  )
}

export function LiveFeedPage() {
  const items = useLiveStore((state) => state.items)
  const pausedBuffer = useLiveStore((state) => state.pausedBuffer)
  const paused = useLiveStore((state) => state.paused)
  const connection = useLiveStore((state) => state.connection)
  const malformedCount = useLiveStore((state) => state.malformedCount)
  const setPaused = useLiveStore((state) => state.setPaused)
  const [severity, setSeverity] = useState('all')
  const [ruleId, setRuleId] = useState('all')
  const [selected, setSelected] = useState<LiveViolation | null>(null)
  const navigate = useNavigate()
  const reducedMotion = useReducedMotion() ?? false
  const rules = usePolicyRules()
  const filtered = useMemo(
    () =>
      items.filter(
        (item) =>
          (severity === 'all' || item.payload.severity === severity) &&
          (ruleId === 'all' || item.payload.rule_id === ruleId),
      ),
    [items, severity, ruleId],
  )
  const call = useCallVerdict(selected?.call_id ?? '')
  const canary = useCanaryStatus()
  const canaryRules = Object.keys(canary.data?.rules ?? {}).length
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Streaming monitor"
        title="Live violation feed"
        description="Validated server-sent events with bounded buffering, resumable cursors, and explicit connection health."
        action={
          <>
            <ConnectionBadge state={connection} />
            <Button
              variant={paused ? 'primary' : 'secondary'}
              size="sm"
              onClick={() => setPaused(!paused)}
            >
              {paused ? <Play size={14} /> : <Pause size={14} />}
              {paused ? `Resume · ${pausedBuffer.length} buffered` : 'Pause feed'}
            </Button>
          </>
        }
      />
      <div className="glass flex flex-wrap items-center gap-2 rounded-card p-3">
        <span className="mr-1 text-xs text-muted">Filter feed</span>
        <Select value={severity} onValueChange={setSeverity}>
          <SelectTrigger aria-label="Filter feed by severity">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All severities</SelectItem>
            {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((value) => (
              <SelectItem key={value} value={value}>
                {value}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={ruleId} onValueChange={setRuleId}>
          <SelectTrigger aria-label="Filter feed by rule">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All rules</SelectItem>
            {(rules.data?.rules ?? []).map((rule) => (
              <SelectItem key={rule.id} value={rule.id}>
                {rule.id} · {rule.severity}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <span className="ml-auto text-[11px] text-muted">
          Buffer {items.length}/500 · {malformedCount} malformed events dropped
        </span>
      </div>
      <GlassPanel
        title="Incoming violations"
        description={`${filtered.length} visible from the live stream buffer`}
      >
        <div
          aria-live="polite"
          aria-relevant="additions"
          aria-atomic="false"
          className="-mx-4 -mb-4 max-h-[68vh] overflow-y-auto rounded-b-card"
        >
          {filtered.length ? (
            <AnimatePresence initial={false}>
              {filtered.map((item) => (
                <ViolationRow
                  key={`${item.id}-${item.verdict_id}`}
                  item={item}
                  onOpen={setSelected}
                  reducedMotion={reducedMotion}
                />
              ))}
            </AnimatePresence>
          ) : (
            <EmptyState
              title={connection === 'live' ? 'No matching live events' : 'Waiting for live events'}
              description={
                connection === 'live'
                  ? 'New violations matching these filters will appear here.'
                  : 'The stream will reconnect automatically when the backend is available.'
              }
            />
          )}
        </div>
        {canaryRules > 0 && (
          <p className="mt-3 text-[10px] text-muted">
            Canary monitor active · {canaryRules} rules in the current sample window
          </p>
        )}
      </GlassPanel>
      <Sheet open={Boolean(selected)} onOpenChange={(open) => !open && setSelected(null)}>
        <SheetContent>
          <DialogTitle className="text-lg font-semibold">Violation event</DialogTitle>
          <DialogDescription className="mt-1 text-xs text-muted">
            Evidence provided by the backend stream payload.
          </DialogDescription>
          {selected && (
            <div className="mt-6 space-y-5">
              <div className="flex flex-wrap gap-2">
                <SeverityBadge severity={selected.payload.severity} />
                <RuleChip id={selected.payload.rule_id} />
              </div>
              <div>
                <p className="text-[10px] uppercase tracking-wider text-muted">Call ID</p>
                <p className="mono mt-1 break-all text-xs">{selected.call_id}</p>
              </div>
              <div>
                <p className="text-[10px] uppercase tracking-wider text-muted">Evidence</p>
                <blockquote className="mono mt-2 rounded-control border border-line/15 bg-black/10 p-3 text-xs leading-6 text-ink">
                  {selected.payload.evidence[0]?.excerpt ?? selected.payload.message}
                </blockquote>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <p className="text-muted">Confidence</p>
                  <p className="mt-1 tabular-nums">
                    {(selected.payload.confidence * 100).toFixed(1)}%
                  </p>
                </div>
                <div>
                  <p className="text-muted">Policy</p>
                  <p className="mono mt-1">{selected.policy_version}</p>
                </div>
              </div>
              {call.data && (
                <p className="text-xs text-muted">
                  Verdict {call.data.verdict.status} · evaluated{' '}
                  {formatDistanceToNow(new Date(call.data.verdict.evaluated_at), {
                    addSuffix: true,
                  })}
                </p>
              )}
              <Button
                className="w-full"
                onClick={() => {
                  navigate(`/calls/${encodeURIComponent(selected.call_id)}`)
                  setSelected(null)
                }}
              >
                Open full call record
                <ArrowUpRight size={14} />
              </Button>
            </div>
          )}
        </SheetContent>
      </Sheet>
    </div>
  )
}
