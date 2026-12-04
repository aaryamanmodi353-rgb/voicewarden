import { useEffect } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { CheckCircle2, CircleAlert, Info, X } from 'lucide-react'
import { create } from 'zustand'
import { IconButton } from './primitives'

type ToastMessage = {
  id: number
  title: string
  description?: string
  kind: 'success' | 'error' | 'info'
}
type ToastState = {
  items: ToastMessage[]
  push: (toast: Omit<ToastMessage, 'id'>) => void
  remove: (id: number) => void
}
const useToastStore = create<ToastState>((set) => ({
  items: [],
  push: (toast) =>
    set((state) => ({
      items: [...state.items.slice(-3), { ...toast, id: Date.now() + Math.random() }],
    })),
  remove: (id) => set((state) => ({ items: state.items.filter((item) => item.id !== id) })),
}))

// eslint-disable-next-line react-refresh/only-export-components
export function toast(message: Omit<ToastMessage, 'id'>) {
  useToastStore.getState().push(message)
}

export function Toaster() {
  const items = useToastStore((state) => state.items)
  const remove = useToastStore((state) => state.remove)
  return (
    <div
      className="fixed bottom-4 right-4 z-[100] flex w-[min(92vw,360px)] flex-col gap-2"
      aria-live="polite"
      aria-atomic="false"
    >
      <AnimatePresence>
        {items.map((item) => (
          <ToastItem key={item.id} item={item} onClose={() => remove(item.id)} />
        ))}
      </AnimatePresence>
    </div>
  )
}

function ToastItem({ item, onClose }: { item: ToastMessage; onClose: () => void }) {
  const reducedMotion = useReducedMotion()
  useEffect(() => {
    const timer = window.setTimeout(onClose, 5000)
    return () => window.clearTimeout(timer)
  }, [onClose])
  const Icon = item.kind === 'success' ? CheckCircle2 : item.kind === 'error' ? CircleAlert : Info
  return (
    <motion.div
      initial={reducedMotion ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={reducedMotion ? undefined : { opacity: 0, x: 16 }}
      className="glass-elevated flex items-start gap-3 rounded-card p-3.5 shadow-xl"
      role="status"
    >
      <Icon
        size={17}
        className={
          item.kind === 'success'
            ? 'mt-0.5 text-teal'
            : item.kind === 'error'
              ? 'mt-0.5 text-rose'
              : 'mt-0.5 text-accent'
        }
      />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-ink">{item.title}</p>
        {item.description && (
          <p className="mt-1 text-xs leading-5 text-muted">{item.description}</p>
        )}
      </div>
      <IconButton label="Dismiss notification" className="h-7 w-7" onClick={onClose}>
        <X size={14} />
      </IconButton>
    </motion.div>
  )
}
