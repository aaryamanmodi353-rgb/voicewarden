import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Command, Search, Sun, Moon, ChevronRight } from 'lucide-react'
import { usePolicy } from '@/api/queries'
import { IconButton, Input, Kbd } from '@/components/ui/primitives'
import { useTheme } from '@/theme/ThemeProvider'
import { useLiveStore } from '@/state/liveStore'

const labels: Record<string, string> = {
  '/': 'Overview',
  '/live': 'Live feed',
  '/violations': 'Violations',
  '/canary': 'Canary lab',
  '/ledger': 'Audit ledger',
  '/review': 'Review queue',
  '/policy': 'Policy',
  '/agents': 'Agents',
  '/system': 'System',
}

export function TopBar({ onCommand }: { onCommand: () => void }) {
  const location = useLocation()
  const navigate = useNavigate()
  const policy = usePolicy()
  const { mode, resolved, setMode } = useTheme()
  const connection = useLiveStore((state) => state.connection)
  const [query, setQuery] = useState('')
  const title = location.pathname.startsWith('/calls/')
    ? 'Call detail'
    : (labels[location.pathname] ?? 'Safety console')
  const search = (event: FormEvent) => {
    event.preventDefault()
    const value = query.trim()
    if (!value) return
    if (/^(synthetic-|[a-f0-9-]{20,})/i.test(value)) navigate(`/calls/${encodeURIComponent(value)}`)
    else navigate(`/violations?agent=${encodeURIComponent(value)}`)
    setQuery('')
  }
  return (
    <header className="workspace-topbar sticky top-0 z-20 flex min-h-[64px] flex-wrap items-center justify-between gap-3 px-5 py-3">
      <div className="flex min-w-0 items-center gap-2">
        <span className="hidden text-xs text-muted md:inline">Workspace</span>
        <ChevronRight size={13} className="hidden text-muted/50 md:block" />
        <h1 className="truncate text-sm font-semibold text-ink">{title}</h1>
      </div>
      <div className="flex flex-1 items-center justify-end gap-2">
        <form className="relative hidden w-full max-w-sm sm:block" onSubmit={search} role="search">
          <Search
            size={14}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
          />
          <Input
            aria-label="Search calls, agents or campaigns"
            placeholder="Search calls, agents or campaigns…"
            className="h-9 pl-9 pr-3"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </form>
        <button
          type="button"
          onClick={onCommand}
          className="hidden h-9 items-center gap-2 rounded-control border border-line/20 bg-white/[.04] px-2.5 text-xs text-muted hover:bg-white/[.08] hover:text-ink md:inline-flex"
          aria-label="Open command palette"
        >
          <Command size={13} />
          Commands
          <Kbd>⌘ K</Kbd>
        </button>
        <div className="hidden items-center gap-1.5 rounded-full border border-line/15 bg-black/[.06] px-2.5 py-1.5 xl:flex">
          <span className="h-1.5 w-1.5 rounded-full bg-teal" />
          <span className="mono text-[10px] text-muted">POLICY</span>
          <span className="mono text-[11px] font-semibold text-ink">
            {policy.data?.policy_version ?? '—'}
          </span>
        </div>
        <div
          className="hidden items-center gap-1.5 rounded-full border border-line/15 bg-black/[.06] px-2.5 py-1.5 lg:flex"
          aria-label={`Violation stream ${connection}`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${connection === 'live' ? 'bg-teal' : connection === 'offline' ? 'bg-rose' : 'bg-amber'}`}
          />
          <span className="text-[10px] text-muted">Stream {connection}</span>
        </div>
        <IconButton
          label={`Switch to ${mode === 'dark' ? 'light' : mode === 'light' ? 'system' : 'dark'} theme`}
          onClick={() => setMode(mode === 'dark' ? 'light' : mode === 'light' ? 'system' : 'dark')}
        >
          {resolved === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </IconButton>
      </div>
    </header>
  )
}
