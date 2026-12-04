import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, fetchMetrics, unwrap } from './client'
import type { ReviewList } from './schemas'
import {
  AgentStatsSchema,
  CallVerdictSchema,
  CanaryRunSchema,
  CanaryStatusSchema,
  HealthSchema,
  LedgerCheckSchema,
  OverviewSchema,
  PolicyActionSchema,
  PolicySchema,
  ReceiptSchema,
  RuleCountsSchema,
  RulesResponseSchema,
  ReviewSchema,
  ShrinkSchema,
  ViolationsSchema,
} from './schemas'

export const queryKeys = {
  overview: ['overview'] as const,
  ruleStats: ['rule-stats'] as const,
  canary: ['canary'] as const,
  violationsRoot: ['violations'] as const,
  violations: (filters: object) => ['violations', filters] as const,
  call: (id: string) => ['call', id] as const,
  ledger: ['ledger'] as const,
  receipt: (id: string) => ['receipt', id] as const,
  reviews: ['reviews'] as const,
  policy: ['policy'] as const,
  rules: ['policy-rules'] as const,
  agents: ['agents'] as const,
  health: ['health'] as const,
  ready: ['ready'] as const,
  metrics: ['metrics'] as const,
}

export function useOverview(refetchInterval = 30_000) {
  return useQuery({
    queryKey: queryKeys.overview,
    queryFn: async () => OverviewSchema.parse(await unwrap(await api.GET('/v1/stats/overview'))),
    refetchInterval,
    staleTime: 10_000,
  })
}
export function useRuleStats(refetchInterval = 60_000) {
  return useQuery({
    queryKey: queryKeys.ruleStats,
    queryFn: async () => RuleCountsSchema.parse(await unwrap(await api.GET('/v1/stats/rules'))),
    refetchInterval,
  })
}
export function useCanaryStatus(refetchInterval = 30_000) {
  return useQuery({
    queryKey: queryKeys.canary,
    queryFn: async () => CanaryStatusSchema.parse(await unwrap(await api.GET('/v1/canary/status'))),
    refetchInterval,
  })
}
export type ViolationFilters = {
  rule?: string
  severity?: string
  agent?: string
  campaign?: string
  since?: string
  until?: string
  cursor?: number
  limit?: number
}
export function useViolations(
  filters: ViolationFilters = {},
  options: { refetchInterval?: number } = {},
) {
  return useQuery({
    queryKey: queryKeys.violations(filters),
    queryFn: async () =>
      ViolationsSchema.parse(
        await unwrap(await api.GET('/v1/violations', { params: { query: filters } })),
      ),
    refetchInterval: options.refetchInterval,
    staleTime: 10_000,
  })
}
export function useCallVerdict(callId: string) {
  return useQuery({
    queryKey: queryKeys.call(callId),
    enabled: Boolean(callId),
    queryFn: async () =>
      CallVerdictSchema.parse(
        await unwrap(
          await api.GET('/v1/calls/{call_id}/verdict', { params: { path: { call_id: callId } } }),
        ),
      ),
  })
}
export function useShrinkCall() {
  return useMutation({
    mutationFn: async ({ callId, ruleId }: { callId: string; ruleId: string }) =>
      ShrinkSchema.parse(
        await unwrap(
          await api.POST('/v1/calls/{call_id}/shrink', {
            params: { path: { call_id: callId } },
            body: { rule_id: ruleId },
          }),
        ),
      ),
  })
}
export function useRunCanary() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () => CanaryRunSchema.parse(await unwrap(await api.POST('/v1/canary/run'))),
    onSuccess: () => cache.invalidateQueries({ queryKey: queryKeys.canary }),
  })
}
export function useLedgerVerify(refetchInterval?: number) {
  return useQuery({
    queryKey: queryKeys.ledger,
    queryFn: async () => LedgerCheckSchema.parse(await unwrap(await api.GET('/v1/ledger/verify'))),
    refetchInterval,
    staleTime: 15_000,
  })
}
export function useVerifyLedger() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () =>
      LedgerCheckSchema.parse(await unwrap(await api.GET('/v1/ledger/verify'))),
    onSuccess: (result) => cache.setQueryData(queryKeys.ledger, result),
  })
}
export function useReceipt(id: string) {
  return useQuery({
    queryKey: queryKeys.receipt(id),
    enabled: Boolean(id),
    queryFn: async () =>
      ReceiptSchema.parse(
        await unwrap(
          await api.GET('/v1/receipts/{verdict_id}', { params: { path: { verdict_id: id } } }),
        ),
      ),
  })
}
export function useReviewList(refetchInterval = 20_000) {
  return useQuery({
    queryKey: queryKeys.reviews,
    queryFn: async () =>
      ReviewSchema.parse(
        await unwrap(await api.GET('/v1/review', { params: { query: { limit: 100 } } })),
      ),
    refetchInterval,
  })
}
export function useClaimReview() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, reviewer }: { id: number; reviewer: string }) =>
      PolicyActionSchema.parse(
        await unwrap(
          await api.POST('/v1/review/{review_id}/claim', {
            params: { path: { review_id: id } },
            body: { reviewer },
          }),
        ),
      ),
    onMutate: async ({ id, reviewer }) => {
      await cache.cancelQueries({ queryKey: queryKeys.reviews })
      const previous = cache.getQueryData<ReviewList>(queryKeys.reviews)
      cache.setQueryData<ReviewList>(queryKeys.reviews, (current) =>
        current
          ? {
              ...current,
              items: current.items.map((item) =>
                item.review_id === id ? { ...item, state: 'CLAIMED', claimed_by: reviewer } : item,
              ),
            }
          : current,
      )
      return { previous }
    },
    onError: (_error, _variables, context) => {
      if (context?.previous) cache.setQueryData(queryKeys.reviews, context.previous)
    },
    onSettled: () => cache.invalidateQueries({ queryKey: queryKeys.reviews }),
  })
}
export function useResolveReview() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async ({
      id,
      label,
      note,
    }: {
      id: number
      label: 'PASS' | 'VIOLATION'
      note?: string
    }) =>
      PolicyActionSchema.parse(
        await unwrap(
          await api.POST('/v1/review/{review_id}/resolve', {
            params: { path: { review_id: id } },
            body: { label, note },
          }),
        ),
      ),
    onMutate: async ({ id }) => {
      await cache.cancelQueries({ queryKey: queryKeys.reviews })
      const previous = cache.getQueryData<ReviewList>(queryKeys.reviews)
      cache.setQueryData<ReviewList>(queryKeys.reviews, (current) =>
        current
          ? { ...current, items: current.items.filter((item) => item.review_id !== id) }
          : current,
      )
      return { previous }
    },
    onError: (_error, _variables, context) => {
      if (context?.previous) cache.setQueryData(queryKeys.reviews, context.previous)
    },
    onSettled: () => cache.invalidateQueries({ queryKey: queryKeys.reviews }),
  })
}
export function usePolicy() {
  return useQuery({
    queryKey: queryKeys.policy,
    queryFn: async () => PolicySchema.parse(await unwrap(await api.GET('/v1/policy'))),
    staleTime: 60_000,
  })
}
export function usePolicyRules(refetchInterval?: number) {
  return useQuery({
    queryKey: queryKeys.rules,
    queryFn: async () => RulesResponseSchema.parse(await unwrap(await api.GET('/v1/policy/rules'))),
    refetchInterval,
    staleTime: 60_000,
  })
}
export function useReloadPolicy() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () =>
      PolicyActionSchema.parse(await unwrap(await api.POST('/v1/policy/reload'))),
    onSuccess: () => {
      void cache.invalidateQueries({ queryKey: queryKeys.policy })
      void cache.invalidateQueries({ queryKey: queryKeys.rules })
    },
  })
}
export function useAgents(refetchInterval = 60_000) {
  return useQuery({
    queryKey: queryKeys.agents,
    queryFn: async () => AgentStatsSchema.parse(await unwrap(await api.GET('/v1/stats/agents'))),
    refetchInterval,
  })
}
export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: async () => HealthSchema.parse(await unwrap(await api.GET('/healthz'))),
    refetchInterval: 15_000,
  })
}
export function useReady() {
  return useQuery({
    queryKey: queryKeys.ready,
    queryFn: async () => HealthSchema.parse(await unwrap(await api.GET('/readyz'))),
    refetchInterval: 15_000,
  })
}
export function useMetrics(refetchInterval = 15_000) {
  return useQuery({ queryKey: queryKeys.metrics, queryFn: fetchMetrics, refetchInterval })
}
