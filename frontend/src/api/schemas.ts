import { z } from 'zod'

export const SeveritySchema = z.enum(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])
export const VerdictStatusSchema = z.enum(['PASS', 'VIOLATION', 'NEEDS_REVIEW'])
export const EvidenceSchema = z.object({
  seq: z.number(),
  start: z.number(),
  end: z.number(),
  excerpt: z.string(),
})
export const ViolationSchema = z.object({
  rule_id: z.string(),
  severity: SeveritySchema,
  message: z.string(),
  confidence: z.number(),
  evidence: z.array(EvidenceSchema),
})
export const VerdictSchema = z.object({
  verdict_id: z.string(),
  call_id: z.string(),
  status: VerdictStatusSchema,
  violations: z.array(ViolationSchema),
  policy_version: z.string(),
  policy_hash: z.string(),
  evaluated_at: z.string(),
  latency_ms: z.number(),
})
export const OverviewSchema = z.object({
  verdicts: z.record(z.string(), z.number()),
  mean_latency_ms: z.number(),
  queue_depth: z.number(),
  policy_version: z.string(),
})
export const RuleCountsSchema = z.object({
  counts: z.record(z.string(), z.number()),
  policy_version: z.string(),
})
export const AgentStatsSchema = z.object({
  agents: z.array(z.object({ agent_id: z.string(), violations: z.number() })),
  policy_version: z.string(),
})
export const CanaryRuleSchema = z.object({
  recall: z.number(),
  correct: z.number(),
  total: z.number(),
  ci95: z.tuple([z.number(), z.number()]),
})
export const CanaryStatusSchema = z.object({
  rules: z.record(z.string(), CanaryRuleSchema),
  drift_alerts: z.array(z.string()),
  policy_version: z.string(),
})
export const CanaryRunSchema = z.object({
  results: z.array(
    z.object({
      expected_rule: z.string(),
      detected_rule: z.string().nullable(),
      passed: z.boolean(),
    }),
  ),
  policy_version: z.string(),
})
export const ReceiptSchema = z.object({
  receipt: z.object({
    verdict_id: z.string(),
    index: z.number(),
    hash: z.string(),
    previous_hash: z.string(),
    policy_version: z.string(),
    policy_hash: z.string(),
    timestamp: z.string(),
  }),
  policy_version: z.string(),
})
export const LedgerCheckSchema = z.object({
  valid: z.boolean(),
  first_broken_index: z.number().nullable(),
  entries_checked: z.number(),
  policy_version: z.string(),
})
export const ViolationsSchema = z.object({
  items: z.array(
    z.object({
      id: z.number(),
      call_id: z.string(),
      verdict_id: z.string(),
      evaluated_at: z.string().optional(),
      payload: ViolationSchema,
    }),
  ),
  next_cursor: z.number().nullable(),
  policy_version: z.string(),
})
export const CallVerdictSchema = z.object({ verdict: VerdictSchema, policy_version: z.string() })
export const PolicySchema = z.object({
  version: z.string(),
  policy_hash: z.string(),
  policy_version: z.string(),
})
export const RuleSchema = z.object({
  id: z.string(),
  type: z.string(),
  enabled: z.boolean(),
  severity: SeveritySchema,
  params: z.record(z.string(), z.unknown()),
})
export const RulesResponseSchema = z.object({
  rules: z.array(RuleSchema),
  policy_version: z.string(),
})
export const ReviewSchema = z.object({
  items: z.array(
    z.object({
      review_id: z.number(),
      state: z.string(),
      claimed_by: z.string().nullable(),
      verdict: VerdictSchema,
    }),
  ),
  policy_version: z.string(),
})
export const ShrinkSchema = z.object({
  result: z.object({
    rule_id: z.string(),
    events_before: z.number(),
    events_after: z.number(),
    reduction_ratio: z.number(),
    trace: z.array(z.unknown()),
  }),
  policy_version: z.string(),
})
export const HealthSchema = z.object({ status: z.string(), policy_version: z.string() })
export const PolicyActionSchema = z.object({ policy_version: z.string() }).passthrough()
export const StatsSchema = z.object({
  verdicts: z.record(z.string(), z.number()),
  mean_latency_ms: z.number(),
  queue_depth: z.number(),
  policy_version: z.string(),
})

export type Violation = z.infer<typeof ViolationSchema>
export type Severity = z.infer<typeof SeveritySchema>
export type Verdict = z.infer<typeof VerdictSchema>
export type CanaryStatus = z.infer<typeof CanaryStatusSchema>
export type Rule = z.infer<typeof RuleSchema>
export type ReviewList = z.infer<typeof ReviewSchema>
export type ViolationRow = z.infer<typeof ViolationsSchema>['items'][number]
