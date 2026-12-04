import { create } from 'zustand'
import type { LiveViolation, StreamState } from '@/api/sse'
import { STREAM_BUFFER_LIMIT } from '@/api/sse'

type LiveState = {
  items: LiveViolation[]
  paused: boolean
  pausedBuffer: LiveViolation[]
  connection: StreamState
  malformedCount: number
  push: (event: LiveViolation) => void
  setPaused: (paused: boolean) => void
  setConnection: (connection: StreamState) => void
  setMalformedCount: (count: number) => void
}

export const useLiveStore = create<LiveState>((set) => ({
  items: [],
  paused: false,
  pausedBuffer: [],
  connection: 'connecting',
  malformedCount: 0,
  push: (event) =>
    set((state) =>
      state.paused
        ? { pausedBuffer: [...state.pausedBuffer, event].slice(-STREAM_BUFFER_LIMIT) }
        : { items: [event, ...state.items].slice(0, STREAM_BUFFER_LIMIT) },
    ),
  setPaused: (paused) =>
    set((state) =>
      paused
        ? { paused: true }
        : {
            paused: false,
            items: [...state.pausedBuffer.slice().reverse(), ...state.items].slice(
              0,
              STREAM_BUFFER_LIMIT,
            ),
            pausedBuffer: [],
          },
    ),
  setConnection: (connection) => set({ connection }),
  setMalformedCount: (malformedCount) => set({ malformedCount }),
}))
