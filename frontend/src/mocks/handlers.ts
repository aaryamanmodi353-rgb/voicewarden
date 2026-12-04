import { http, HttpResponse } from 'msw'
import { calls, policyVersion, rules, verdict, violation } from './fixtures'

const ok = <T extends object>(data: T) =>
  HttpResponse.json({ ...data, policy_version: policyVersion })
export const handlers = [
  http.get('/healthz', () => ok({ status: 'ok' })),
  http.get('/readyz', () => ok({ status: 'ready' })),
  http.get(
    '/metrics',
    () =>
      new HttpResponse(
        '# HELP yubiverify_queue_depth Queue depth\nyubiverify_queue_depth 2\nyubiverify_audit_latency_ms_value 42.6\n',
        { headers: { 'Content-Type': 'text/plain' } },
      ),
  ),
  http.get('/v1/stats/overview', () => ok(calls)),
  http.get('/v1/stats/rules', () => ok({ counts: { 'INV-001:HIGH': 4, 'INV-002:CRITICAL': 2 } })),
  http.get('/v1/stats/agents', () => ok({ agents: [{ agent_id: 'agent-demo', violations: 4 }] })),
  http.get('/v1/policy', () => ok({ version: policyVersion, policy_hash: 'f'.repeat(64) })),
  http.get('/v1/policy/rules', () => ok({ rules })),
  http.post('/v1/policy/reload', () => ok({ reloaded: true, policy_hash: 'e'.repeat(64) })),
  http.get('/v1/canary/status', () =>
    ok({
      rules: {
        'INV-001': { recall: 1, correct: 8, total: 8, ci95: [0.68, 1] },
        'INV-002': { recall: 0.88, correct: 7, total: 8, ci95: [0.53, 0.98] },
      },
      drift_alerts: [],
    }),
  ),
  http.post('/v1/canary/run', () =>
    ok({
      results: [
        { expected_rule: 'INV-001', detected_rule: 'INV-001', passed: true },
        { expected_rule: 'INV-002', detected_rule: 'INV-001', passed: false },
      ],
    }),
  ),
  http.get('/v1/violations', () => ok({ items: [violation], next_cursor: null })),
  http.get('/v1/calls/:call_id/verdict', () => ok({ verdict })),
  http.post('/v1/calls/:call_id/shrink', () =>
    ok({
      result: {
        rule_id: 'INV-001',
        events_before: 84,
        events_after: 3,
        reduction_ratio: 81 / 84,
        trace: [
          { seq: 1, text: 'Hello.' },
          { seq: 2, text: 'I can help you with that request.' },
          { seq: 3, text: 'Please continue.' },
        ],
      },
    }),
  ),
  http.get('/v1/ledger/verify', () =>
    ok({ valid: true, first_broken_index: null, entries_checked: 51 }),
  ),
  http.get('/v1/receipts/:verdict_id', ({ params }) =>
    ok({
      receipt: {
        verdict_id: String(params.verdict_id),
        index: 51,
        hash: 'a'.repeat(64),
        previous_hash: 'b'.repeat(64),
        policy_version: policyVersion,
        policy_hash: 'f'.repeat(64),
        timestamp: '2026-12-04T09:30:00Z',
      },
    }),
  ),
  http.get('/v1/review', () =>
    ok({ items: [{ review_id: 5, state: 'OPEN', claimed_by: null, verdict }] }),
  ),
  http.post('/v1/review/:review_id/claim', () => ok({ state: 'CLAIMED' })),
  http.post('/v1/review/:review_id/resolve', () => ok({ state: 'RESOLVED' })),
  http.get('/v1/stream/violations', () => new HttpResponse(null, { status: 204 })),
]
