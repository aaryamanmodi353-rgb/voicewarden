import { useNavigate } from 'react-router-dom'
import { ArrowUpRight } from 'lucide-react'
import { shortRuleName } from '@/lib/rules'
import { Badge } from '@/components/ui/primitives'

export function RuleChip({ id, linked = false }: { id: string; linked?: boolean }) {
  const navigate = useNavigate()
  return (
    <Badge tone="indigo" className={linked ? 'cursor-pointer hover:bg-accent/20' : undefined}>
      {linked ? (
        <button
          type="button"
          onClick={() => navigate(`/violations?rule=${encodeURIComponent(id)}`)}
          className="inline-flex items-center gap-1.5"
          aria-label={`Filter violations by ${id}`}
        >
          <span className="mono">{id}</span>
          <span className="text-muted">{shortRuleName(id)}</span>
          <ArrowUpRight size={11} />
        </button>
      ) : (
        <>
          <span className="mono">{id}</span>
          <span className="text-muted">{shortRuleName(id)}</span>
        </>
      )}
    </Badge>
  )
}
