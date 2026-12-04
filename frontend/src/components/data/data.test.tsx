import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { SeverityBadge } from './SeverityBadge'
import { VerdictBadge } from './VerdictBadge'
import { ConfidenceBar } from './ConfidenceBar'
import { FilterBar } from './FilterBar'
import { ChainVisualizer } from '@/features/ledger/ChainVisualizer'
import { ShrinkPanel } from '@/features/calls/ShrinkPanel'
import { normalizeApiError } from '@/api/errors'
import { TooltipProvider } from '@/components/ui/primitives'
import { policyVersion, rules, verdict } from '@/mocks/fixtures'
import type { Rule, Verdict } from '@/api/schemas'

vi.mock('@/api/queries', () => ({
  useShrinkCall: () => ({
    mutateAsync: vi.fn().mockResolvedValue({
      result: {
        rule_id: 'INV-001',
        events_before: 84,
        events_after: 3,
        reduction_ratio: 81 / 84,
        trace: [{ seq: 1, text: 'safe text' }],
      },
      policy_version: 'policy.v1',
    }),
    isPending: false,
  }),
}))

describe('status, confidence and chain indicators', () => {
  it('labels severity and verdict with text', () => {
    render(
      <TooltipProvider>
        <SeverityBadge severity="CRITICAL" />
        <VerdictBadge status="NEEDS_REVIEW" />
      </TooltipProvider>,
    )
    expect(screen.getByText('CRITICAL')).toBeInTheDocument()
    expect(screen.getByText('NEEDS REVIEW')).toBeInTheDocument()
  })
  it('exposes point estimate and Wilson bounds', () => {
    render(
      <TooltipProvider>
        <ConfidenceBar value={0.8} interval={[0.5, 0.95]} />
      </TooltipProvider>,
    )
    expect(
      screen.getByLabelText(/Recall 80.0 percent, Wilson interval 50.0 to 95.0 percent/),
    ).toBeInTheDocument()
  })
  it('highlights the first broken ledger index', () => {
    render(<ChainVisualizer valid={false} firstBrokenIndex={7} entriesChecked={12} />)
    expect(screen.getByText('First broken index')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Copy hash 7' })).toBeInTheDocument()
  })
})

describe('filters and shrinker', () => {
  it('syncs filter changes into search params', async () => {
    function LocationProbe() {
      const location = useLocation()
      return <output data-testid="search">{location.search}</output>
    }
    render(
      <MemoryRouter initialEntries={['/violations']}>
        <FilterBar rules={rules as unknown as Rule[]} />
        <LocationProbe />
      </MemoryRouter>,
    )
    expect(screen.getByRole('combobox', { name: 'Filter by rule' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('combobox', { name: 'Filter by rule' }))
    await userEvent.click(await screen.findByRole('option', { name: 'INV-001 · HIGH' }))
    expect(await screen.findByTestId('search')).toHaveTextContent('rule=INV-001')
  })
  it('renders the minimized trace returned by the API', async () => {
    render(
      <ShrinkPanel
        callId={verdict.call_id}
        violations={verdict.violations as unknown as Verdict['violations']}
      />,
    )
    await userEvent.click(await screen.findByRole('button', { name: /Minimize this call/i }))
    expect(await screen.findByText(/84 original events/)).toBeInTheDocument()
    expect(screen.getByText(/safe text/)).toBeInTheDocument()
  })
})

it('normalizes RFC 7807 problem details', async () => {
  const error = await normalizeApiError(new Response(null, { status: 422 }), {
    type: 'about:blank',
    title: 'Invalid request',
    status: 422,
    detail: 'rule_id is required',
    policy_version: policyVersion,
  })
  expect(error.title).toBe('Invalid request')
  expect(error.detail).toBe('rule_id is required')
  expect(error.status).toBe(422)
})
