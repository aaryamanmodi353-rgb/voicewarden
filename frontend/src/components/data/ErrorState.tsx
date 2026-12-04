import { RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/primitives'
import type { ApiError } from '@/api/errors'

export function ErrorState({ error, onRetry }: { error: ApiError | Error; onRetry: () => void }) {
  const problem = error as ApiError
  return (
    <div role="alert" className="glass rounded-card border-rose/30 p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-rose">
            {problem.title ?? 'Unable to load this view'}
          </p>
          <p className="mt-1 max-w-2xl text-xs leading-5 text-muted">
            {problem.detail ?? error.message}
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RefreshCw size={14} /> Retry
        </Button>
      </div>
    </div>
  )
}
