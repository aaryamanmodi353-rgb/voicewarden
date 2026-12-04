import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AudioLines, Check, FileCheck2, RotateCcw, Search, ShieldCheck } from 'lucide-react'
import { useCanaryStatus, useReloadPolicy, useRunCanary } from '@/api/queries'
import { useHotkeys } from '@/hooks/useHotkeys'
import { toast } from '@/components/ui/Toast'
import {
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  Input,
} from '@/components/ui/primitives'

const pages = [
  { label: 'Overview', href: '/', Icon: ShieldCheck },
  { label: 'Live feed', href: '/live', Icon: AudioLines },
  { label: 'Violations', href: '/violations', Icon: Search },
  { label: 'Canary lab', href: '/canary', Icon: AudioLines },
  { label: 'Audit ledger', href: '/ledger', Icon: FileCheck2 },
  { label: 'Review queue', href: '/review', Icon: Check },
  { label: 'Policy', href: '/policy', Icon: RotateCcw },
  { label: 'Agents', href: '/agents', Icon: ShieldCheck },
  { label: 'System', href: '/system', Icon: AudioLines },
]

export function CommandPalette({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const runCanary = useRunCanary()
  const reloadPolicy = useReloadPolicy()
  const canaryStatus = useCanaryStatus()
  const actions = useMemo(
    () => pages.filter((page) => page.label.toLowerCase().includes(query.toLowerCase())),
    [query],
  )
  useHotkeys('mod+k', () => onOpenChange(true))
  useEffect(() => {
    if (!open) setQuery('')
  }, [open])
  const go = (href: string) => {
    navigate(href)
    onOpenChange(false)
  }
  const triggerCanary = async () => {
    try {
      const result = await runCanary.mutateAsync()
      const misses = result.results.filter((item) => !item.passed).length
      toast({
        kind: misses ? 'error' : 'success',
        title: 'Canary batch complete',
        description: `${result.results.length} rules exercised · ${misses} missed`,
      })
      onOpenChange(false)
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Canary run failed',
        description: error instanceof Error ? error.message : 'Try again.',
      })
    }
  }
  const reload = async () => {
    try {
      await reloadPolicy.mutateAsync()
      toast({
        kind: 'success',
        title: 'Policy reloaded',
        description: 'New calls use the validated policy snapshot.',
      })
      onOpenChange(false)
    } catch (error) {
      toast({
        kind: 'error',
        title: 'Policy reload failed',
        description: error instanceof Error ? error.message : 'Try again.',
      })
    }
  }
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="w-[min(94vw,560px)] p-0">
        <DialogTitle className="sr-only">Command palette</DialogTitle>
        <DialogDescription className="sr-only">
          Jump to pages or run operational actions.
        </DialogDescription>
        <div className="flex items-center gap-3 border-b border-line/15 px-4 py-4">
          <Search size={17} className="text-muted" />
          <Input
            autoFocus
            aria-label="Search commands"
            className="h-8 border-0 bg-transparent px-0 shadow-none focus:ring-0"
            placeholder="Jump to a page or search a call ID…"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <div className="max-h-[62vh] overflow-y-auto p-3">
          <p className="px-2 pb-2 text-[10px] font-semibold uppercase tracking-[.14em] text-muted">
            Pages
          </p>
          {actions.map(({ label, href, Icon }) => (
            <button
              type="button"
              key={href}
              onClick={() => go(href)}
              className="flex w-full items-center gap-3 rounded-control px-3 py-2.5 text-left text-sm text-muted hover:bg-white/[.07] hover:text-ink"
            >
              <Icon size={15} />
              {label}
            </button>
          ))}
          {query && /^(synthetic-|[a-f0-9-]{20,})/i.test(query.trim()) && (
            <button
              type="button"
              onClick={() => go(`/calls/${encodeURIComponent(query.trim())}`)}
              className="flex w-full items-center gap-3 rounded-control px-3 py-2.5 text-left text-sm text-muted hover:bg-white/[.07] hover:text-ink"
            >
              <Search size={15} />
              Open call {query.trim()}
            </button>
          )}
          <p className="px-2 pb-2 pt-4 text-[10px] font-semibold uppercase tracking-[.14em] text-muted">
            Actions
          </p>
          <Button
            className="mb-1 w-full justify-start"
            variant="ghost"
            onClick={() => void triggerCanary()}
            disabled={runCanary.isPending}
          >
            <AudioLines size={15} />
            {runCanary.isPending ? 'Running canaries…' : 'Run canary batch'}
            <span className="ml-auto text-[10px] text-muted">
              {Object.keys(canaryStatus.data?.rules ?? {}).length} recent rules
            </span>
          </Button>
          <Button
            className="w-full justify-start"
            variant="ghost"
            onClick={() => void reload()}
            disabled={reloadPolicy.isPending}
          >
            <RotateCcw size={15} />
            {reloadPolicy.isPending ? 'Reloading…' : 'Reload policy'}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
