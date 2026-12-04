import { z } from 'zod'

const LiveViolationSchema = z.object({
  id: z.number(),
  call_id: z.string(),
  verdict_id: z.string(),
  payload: z.object({
    rule_id: z.string(),
    severity: z.enum(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']),
    message: z.string(),
    confidence: z.number(),
    evidence: z.array(
      z.object({ seq: z.number(), start: z.number(), end: z.number(), excerpt: z.string() }),
    ),
  }),
  policy_version: z.string(),
})

export type LiveViolation = z.infer<typeof LiveViolationSchema>
export type StreamState = 'connecting' | 'live' | 'reconnecting' | 'offline'
export const STREAM_BUFFER_LIMIT = 500

type Listener = {
  event: (row: LiveViolation) => void
  state: (state: StreamState) => void
  malformed: (count: number) => void
}

/** Opens a resumable SSE stream, validating payloads and bounding reconnect work. */
export function connectViolationStream(listener: Listener) {
  let source: EventSource | undefined
  let stopped = false
  let retry = 0
  let lastId = 0
  let malformed = 0
  let timer = 0
  const buffer: LiveViolation[] = []
  let bufferIndex = 0
  const open = () => {
    if (stopped) return
    if (!navigator.onLine) {
      listener.state('offline')
      return
    }
    listener.state(retry ? 'reconnecting' : 'connecting')
    source = new EventSource(`/v1/stream/violations?request_id=${lastId}`)
    source.onopen = () => {
      retry = 0
      listener.state('live')
    }
    source.addEventListener('violation', (raw) => {
      try {
        const message = raw as MessageEvent<string>
        const event = LiveViolationSchema.safeParse(JSON.parse(message.data) as unknown)
        if (!event.success) {
          malformed += 1
          listener.malformed(malformed)
          return
        }
        lastId = event.data.id
        buffer.push(event.data)
        if (buffer.length > STREAM_BUFFER_LIMIT)
          buffer.splice(0, buffer.length - STREAM_BUFFER_LIMIT)
        bufferIndex = buffer.length
        listener.event(event.data)
      } catch {
        malformed += 1
        listener.malformed(malformed)
      }
    })
    source.onerror = () => {
      source?.close()
      if (stopped) return
      retry = Math.min(retry + 1, 8)
      listener.state(navigator.onLine ? 'reconnecting' : 'offline')
      const base = Math.min(30_000, 500 * 2 ** retry)
      timer = window.setTimeout(open, base * (0.75 + Math.random() * 0.5))
    }
  }
  const online = () => {
    if (!source && !stopped) open()
  }
  const offline = () => {
    source?.close()
    source = undefined
    listener.state('offline')
  }
  window.addEventListener('online', online)
  window.addEventListener('offline', offline)
  open()
  return {
    get buffer() {
      return buffer.slice(Math.max(0, bufferIndex - STREAM_BUFFER_LIMIT))
    },
    close() {
      stopped = true
      window.clearTimeout(timer)
      source?.close()
      window.removeEventListener('online', online)
      window.removeEventListener('offline', offline)
    },
  }
}
