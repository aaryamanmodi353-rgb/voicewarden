import { formatDistanceToNow, parseISO } from 'date-fns'
import { formatInTimeZone } from 'date-fns-tz'

export function formatAbsoluteTime(
  iso: string,
  timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone,
) {
  return formatInTimeZone(parseISO(iso), timeZone, 'PPpp zzz')
}

export function formatRelativeTime(iso: string) {
  return formatDistanceToNow(parseISO(iso), { addSuffix: true })
}
