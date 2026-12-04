import { AlertTriangle, BadgeCheck, CircleHelp } from 'lucide-react'
import type { Verdict } from '@/api/schemas'
import { RuleChip } from '@/components/data/RuleChip'
import { SeverityBadge } from '@/components/data/SeverityBadge'
import { VerdictBadge } from '@/components/data/VerdictBadge'
import { GlassPanel } from '@/components/glass/GlassPanel'
import { HashText } from '@/components/data/HashText'
import { RelativeTime } from '@/components/data/RelativeTime'

export function VerdictSummary({ verdict }: { verdict: Verdict }) {
  const Icon =
    verdict.status === 'PASS'
      ? BadgeCheck
      : verdict.status === 'VIOLATION'
        ? AlertTriangle
        : CircleHelp
  const maxConfidence = Math.max(0, ...verdict.violations.map((item) => item.confidence))
  return (
    <GlassPanel
      title="Verdict summary"
      description="Decision metadata persisted by the audit worker"
    >
      <div className="flex items-center justify-between gap-3">
        <VerdictBadge status={verdict.status} />
        <Icon
          size={20}
          className={
            verdict.status === 'PASS'
              ? 'text-teal'
              : verdict.status === 'VIOLATION'
                ? 'text-rose'
                : 'text-amber'
          }
        />
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3">
        <div className="rounded-control border border-line/10 bg-black/[.05] p-3">
          <p className="text-[10px] uppercase tracking-wider text-muted">Max confidence</p>
          <p className="mt-1.5 text-lg font-semibold tabular-nums">
            {(maxConfidence * 100).toFixed(1)}%
          </p>
        </div>
        <div className="rounded-control border border-line/10 bg-black/[.05] p-3">
          <p className="text-[10px] uppercase tracking-wider text-muted">Audit latency</p>
          <p className="mt-1.5 text-lg font-semibold tabular-nums">
            {verdict.latency_ms.toFixed(1)}
            <span className="ml-1 text-xs font-normal text-muted">ms</span>
          </p>
        </div>
      </div>
      <div className="mt-4 space-y-3 border-t border-line/10 pt-3 text-xs">
        <div className="flex justify-between gap-3">
          <span className="text-muted">Policy version</span>
          <span className="mono">{verdict.policy_version}</span>
        </div>
        <div>
          <p className="mb-1 text-muted">Policy hash</p>
          <HashText value={verdict.policy_hash} length={20} />
        </div>
        <div className="flex justify-between gap-3">
          <span className="text-muted">Evaluated</span>
          <RelativeTime value={verdict.evaluated_at} />
        </div>
        <div className="flex justify-between gap-3">
          <span className="text-muted">Decision tier</span>
          <span className="text-muted">Not exposed by API</span>
        </div>
      </div>
      {verdict.violations.length > 0 && (
        <div className="mt-4 border-t border-line/10 pt-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted">
            Triggered invariants
          </p>
          <div className="flex flex-wrap gap-2">
            {verdict.violations.map((item, index) => (
              <div key={`${item.rule_id}-${index}`} className="flex flex-wrap items-center gap-1.5">
                <RuleChip id={item.rule_id} />
                <SeverityBadge severity={item.severity} />
              </div>
            ))}
          </div>
        </div>
      )}
    </GlassPanel>
  )
}
