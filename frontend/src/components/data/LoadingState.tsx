import { Skeleton } from '@/components/ui/primitives'

export function LoadingState({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-label="Loading content" role="status">
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} className="h-12 border border-line/10 bg-white/[.04]" />
      ))}
    </div>
  )
}
