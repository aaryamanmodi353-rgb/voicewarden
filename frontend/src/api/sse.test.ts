import { describe, expect, it, vi } from 'vitest'
import { connectViolationStream } from './sse'

class MockEventSource {
  static current: MockEventSource
  onopen: (() => void) | null = null
  onerror: (() => void) | null = null
  listener: ((event: Event) => void) | undefined
  closed = false
  constructor(readonly url: string) {
    MockEventSource.current = this
  }
  addEventListener(_name: string, listener: EventListenerOrEventListenerObject) {
    this.listener = listener as (event: Event) => void
  }
  close() {
    this.closed = true
  }
  emit(data: string) {
    this.listener?.({ data } as MessageEvent<string>)
  }
}

describe('violation stream', () => {
  it('drops malformed payloads, counts them and enters reconnecting state', () => {
    vi.stubGlobal('EventSource', MockEventSource)
    const state = vi.fn()
    const malformed = vi.fn()
    const stream = connectViolationStream({ event: vi.fn(), state, malformed })
    MockEventSource.current.emit('{bad json')
    expect(malformed).toHaveBeenCalledWith(1)
    MockEventSource.current.onerror?.()
    expect(state).toHaveBeenCalledWith('reconnecting')
    expect(MockEventSource.current.closed).toBe(true)
    stream.close()
    vi.unstubAllGlobals()
  })
})
