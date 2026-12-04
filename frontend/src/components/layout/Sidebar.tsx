import { NavLink } from 'react-router-dom'
import {
  Activity,
  AudioLines,
  Blocks,
  Bot,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileCheck2,
  Gauge,
  Hexagon,
  LayoutDashboard,
  Radio,
  Shield,
  ShieldCheck,
} from 'lucide-react'
import { useUiStore } from '@/state/uiStore'
import { useHealth } from '@/api/queries'
import { IconButton } from '@/components/ui/primitives'

const sections = [
  {
    label: 'Monitor',
    links: [
      { to: '/', label: 'Overview', Icon: LayoutDashboard, end: true },
      { to: '/live', label: 'Live feed', Icon: Radio },
      { to: '/violations', label: 'Violations', Icon: Shield },
    ],
  },
  {
    label: 'Investigate',
    links: [
      { to: '/canary', label: 'Canary lab', Icon: AudioLines },
      { to: '/ledger', label: 'Audit ledger', Icon: FileCheck2 },
      { to: '/review', label: 'Review queue', Icon: ClipboardCheck },
    ],
  },
  {
    label: 'Configure',
    links: [
      { to: '/policy', label: 'Policy', Icon: Blocks },
      { to: '/agents', label: 'Agents', Icon: Bot },
      { to: '/system', label: 'System', Icon: Gauge },
    ],
  },
]

export function Sidebar() {
  const collapsed = useUiStore((state) => state.sidebarCollapsed)
  const toggle = useUiStore((state) => state.toggleSidebar)
  const health = useHealth()
  return (
    <aside
      className={`workspace-sidebar z-30 hidden md:flex md:flex-col ${collapsed ? 'is-collapsed' : ''}`}
      aria-label="Primary navigation"
    >
      <div
        className={`flex h-16 items-center gap-3 border-b border-line/10 px-4 ${collapsed ? 'justify-center px-2' : ''}`}
      >
        <span className="to-teal-400/20 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500/30 text-teal shadow-inner">
          <Hexagon size={20} strokeWidth={1.8} />
        </span>
        {!collapsed && (
          <div className="min-w-0">
            <p className="text-sm font-semibold tracking-tight">VoiceWarden</p>
            <p className="mt-0.5 text-[10px] uppercase tracking-[.16em] text-muted">
              Safety console
            </p>
          </div>
        )}
        {!collapsed && (
          <IconButton label="Collapse sidebar" className="ml-auto h-7 w-7" onClick={toggle}>
            <ChevronLeft size={16} />
          </IconButton>
        )}
        {collapsed && (
          <IconButton
            label="Expand sidebar"
            className="absolute -right-3 top-4 h-7 w-7 border border-line/20 bg-panel shadow"
            onClick={toggle}
          >
            <ChevronRight size={15} />
          </IconButton>
        )}
      </div>
      <nav className="scrollbar-subtle flex-1 space-y-5 overflow-y-auto px-2 py-4">
        {sections.map((section) => (
          <div key={section.label}>
            <p
              className={`mb-2 px-3 text-[10px] font-semibold uppercase tracking-[.16em] text-muted/70 ${collapsed ? 'sr-only' : ''}`}
            >
              {section.label}
            </p>
            <div className="space-y-1">
              {section.links.map(({ to, label, Icon, ...route }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={'end' in route ? route.end : false}
                  title={collapsed ? label : undefined}
                  aria-label={collapsed ? label : undefined}
                  className={({ isActive }) =>
                    `group relative flex h-10 items-center gap-3 rounded-control px-3 text-xs font-medium transition-colors ${collapsed ? 'justify-center px-0' : ''} ${isActive ? 'bg-accent/15 text-ink' : 'text-muted hover:bg-white/[.05] hover:text-ink'}`
                  }
                >
                  <span className="absolute inset-y-2 left-0 w-0.5 rounded-full bg-accent opacity-0 transition-opacity group-[.active]:opacity-100" />
                  <Icon size={16} className="shrink-0" />
                  <span className="sidebar-label truncate">{label}</span>
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>
      <div
        className={`mx-2 mb-2 rounded-control border border-line/10 bg-black/[.07] p-3 ${collapsed ? 'flex justify-center px-0' : ''}`}
      >
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${health.data?.status === 'ok' ? 'bg-teal shadow-[0_0_8px_#2dd4bf]' : health.isError ? 'bg-rose' : 'animate-pulse bg-amber'}`}
            aria-hidden="true"
          />
          {!collapsed && (
            <>
              <span className="text-[11px] font-medium text-ink">
                {health.data?.status === 'ok'
                  ? 'Systems nominal'
                  : health.isError
                    ? 'API unavailable'
                    : 'Checking health'}
              </span>
              <Activity size={13} className="ml-auto text-muted" />
            </>
          )}
        </div>
        {!collapsed && <p className="mt-2 text-[10px] text-muted">Policy enforcement active</p>}
      </div>
      <div className="flex items-center gap-2 border-t border-line/10 p-3 text-[10px] text-muted">
        <ShieldCheck size={13} className="text-teal" />
        {!collapsed && <span>Evidence-first auditing</span>}
      </div>
    </aside>
  )
}
