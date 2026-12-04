import { AlertTriangle, ShieldAlert, ShieldCheck, ShieldQuestion } from 'lucide-react'
import type { Severity } from '@/api/schemas'
import { Badge } from '@/components/ui/primitives'

const style = {
  CRITICAL: { tone: 'rose' as const, Icon: ShieldAlert },
  HIGH: { tone: 'orange' as const, Icon: AlertTriangle },
  MEDIUM: { tone: 'amber' as const, Icon: ShieldQuestion },
  LOW: { tone: 'teal' as const, Icon: ShieldCheck },
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  const { tone, Icon } = style[severity]
  return (
    <Badge tone={tone}>
      <Icon size={12} aria-hidden="true" />
      {severity}
    </Badge>
  )
}
