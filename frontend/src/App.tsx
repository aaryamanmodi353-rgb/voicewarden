import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { OverviewPage } from '@/features/overview/OverviewPage'
import { LiveFeedPage } from '@/features/live/LiveFeedPage'
import { ViolationsPage } from '@/features/violations/ViolationsPage'
import { CallDetailPage } from '@/features/calls/CallDetailPage'
import { CanaryLabPage } from '@/features/canary/CanaryLabPage'
import { LedgerPage } from '@/features/ledger/LedgerPage'
import { ReviewQueuePage } from '@/features/review/ReviewQueuePage'
import { PolicyPage } from '@/features/policy/PolicyPage'
import { AgentsPage } from '@/features/agents/AgentsPage'
import { SystemStatusPage } from '@/features/system/SystemStatusPage'

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="live" element={<LiveFeedPage />} />
        <Route path="violations" element={<ViolationsPage />} />
        <Route path="calls/:callId" element={<CallDetailPage />} />
        <Route path="canary" element={<CanaryLabPage />} />
        <Route path="ledger" element={<LedgerPage />} />
        <Route path="review" element={<ReviewQueuePage />} />
        <Route path="policy" element={<PolicyPage />} />
        <Route path="agents" element={<AgentsPage />} />
        <Route path="system" element={<SystemStatusPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
