import { useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { AuroraBackground } from '@/components/glass/AuroraBackground'
import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { CommandPalette } from './CommandPalette'
import { Toaster } from '@/components/ui/Toast'
import { TooltipProvider } from '@/components/ui/primitives'
import { useLiveViolations } from '@/hooks/useLiveViolations'
import { useUiStore } from '@/state/uiStore'

export function AppShell() {
  const [commandOpen, setCommandOpen] = useState(false)
  const collapsed = useUiStore((state) => state.sidebarCollapsed)
  const location = useLocation()
  const reducedMotion = useReducedMotion()
  useLiveViolations()
  return (
    <TooltipProvider delayDuration={250}>
      <div className="app-frame">
        <AuroraBackground />
        <a
          href="#main-content"
          className="sr-only-focusable glass fixed left-3 top-3 z-[100] rounded-control px-3 py-2 text-sm"
        >
          Skip to content
        </a>
        <div className={`workspace-window ${collapsed ? 'sidebar-collapsed' : ''}`}>
          <Sidebar />
          <div className="workspace-content">
            <TopBar onCommand={() => setCommandOpen(true)} />
            <main id="main-content" tabIndex={-1} className="workspace-main outline-none">
              <div className="mx-auto max-w-[1720px]">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={location.pathname}
                    initial={reducedMotion ? false : { opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={reducedMotion ? undefined : { opacity: 0, y: -3 }}
                    transition={{ duration: reducedMotion ? 0 : 0.16 }}
                  >
                    <Outlet />
                  </motion.div>
                </AnimatePresence>
              </div>
            </main>
          </div>
        </div>
        <CommandPalette open={commandOpen} onOpenChange={setCommandOpen} />
        <Toaster />
      </div>
    </TooltipProvider>
  )
}
