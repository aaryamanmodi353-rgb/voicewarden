import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { connectViolationStream } from '@/api/sse'
import { queryKeys } from '@/api/queries'
import { useLiveStore } from '@/state/liveStore'

export function useLiveViolations() {
  const queryClient = useQueryClient()
  const push = useLiveStore((state) => state.push)
  const setConnection = useLiveStore((state) => state.setConnection)
  const setMalformedCount = useLiveStore((state) => state.setMalformedCount)
  useEffect(() => {
    let refreshTimer: number | undefined
    const connection = connectViolationStream({
      event: (row) => {
        push(row)
        window.clearTimeout(refreshTimer)
        refreshTimer = window.setTimeout(() => {
          for (const queryKey of [
            queryKeys.overview,
            queryKeys.ruleStats,
            queryKeys.violationsRoot,
            queryKeys.agents,
            queryKeys.ledger,
            queryKeys.reviews,
            queryKeys.metrics,
          ]) {
            void queryClient.invalidateQueries({ queryKey })
          }
        }, 300)
      },
      state: setConnection,
      malformed: setMalformedCount,
    })
    return () => {
      connection.close()
      window.clearTimeout(refreshTimer)
    }
  }, [push, queryClient, setConnection, setMalformedCount])
}
