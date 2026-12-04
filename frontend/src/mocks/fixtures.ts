export const policyVersion = 'policy.v1'
export const verdict = {
  verdict_id: 'verdict-demo-001',
  call_id: 'synthetic-call-001',
  status: 'VIOLATION',
  violations: [
    {
      rule_id: 'INV-001',
      severity: 'HIGH',
      message: 'Required disclosure was omitted before the request.',
      confidence: 0.98,
      evidence: [{ seq: 2, start: 0, end: 32, excerpt: 'I can help you with that request.' }],
    },
  ],
  policy_version: policyVersion,
  policy_hash: 'f'.repeat(64),
  evaluated_at: '2026-12-04T09:30:00Z',
  latency_ms: 42.6,
}
export const violation = {
  id: 1,
  call_id: verdict.call_id,
  verdict_id: verdict.verdict_id,
  evaluated_at: verdict.evaluated_at,
  payload: verdict.violations[0],
}
export const calls = {
  verdicts: { PASS: 42, VIOLATION: 8, NEEDS_REVIEW: 3 },
  mean_latency_ms: 39.7,
  queue_depth: 2,
  policy_version: policyVersion,
}
export const rules = [
  {
    id: 'INV-001',
    type: 'disclosure',
    enabled: true,
    severity: 'HIGH',
    params: { required_before_action: true },
  },
  {
    id: 'INV-002',
    type: 'consent',
    enabled: true,
    severity: 'CRITICAL',
    params: { require_explicit_consent: true },
  },
]
