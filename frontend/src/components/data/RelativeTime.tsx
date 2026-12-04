import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/primitives'
import { formatAbsoluteTime, formatRelativeTime } from '@/lib/time'

export function RelativeTime({ value, timeZone }: { value: string; timeZone?: string }) {
  const zone = timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone
  const absolute = formatAbsoluteTime(value, zone)
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <time
          dateTime={value}
          title={absolute}
          className="cursor-default whitespace-nowrap text-xs text-muted"
        >
          {formatRelativeTime(value)}
        </time>
      </TooltipTrigger>
      <TooltipContent>{absolute}</TooltipContent>
    </Tooltip>
  )
}
