import { Check, CircleAlert, CircleHelp } from 'lucide-react'
import type { VerdictStatusSchema } from '@/api/schemas'
import type { z } from 'zod'
import { Badge } from '@/components/ui/primitives'

type Status = z.infer<typeof VerdictStatusSchema>
const options = {
  PASS: { tone: 'teal' as const, Icon: Check },
  VIOLATION: { tone: 'rose' as const, Icon: CircleAlert },
  NEEDS_REVIEW: { tone: 'amber' as const, Icon: CircleHelp },
}

export function VerdictBadge({ status }: { status: Status }) {
  const { tone, Icon } = options[status]
  return (
    <Badge tone={tone}>
      <Icon size={12} aria-hidden="true" />
      {status.replace('_', ' ')}
    </Badge>
  )
}
