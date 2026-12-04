import { create } from 'zustand'

type UiState = {
  sidebarCollapsed: boolean
  dense: boolean
  feedPaused: boolean
  toggleSidebar: () => void
  toggleDensity: () => void
  setFeedPaused: (paused: boolean) => void
}

export const useUiStore = create<UiState>((set) => ({
  sidebarCollapsed: false,
  dense: false,
  feedPaused: false,
  toggleSidebar: () => set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
  toggleDensity: () => set((state) => ({ dense: !state.dense })),
  setFeedPaused: (feedPaused) => set({ feedPaused }),
}))
