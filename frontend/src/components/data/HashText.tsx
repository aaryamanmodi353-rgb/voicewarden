import { Check, Copy } from 'lucide-react'
import { useClipboard } from '@/hooks/useClipboard'

export function HashText({ value, length = 14 }: { value: string; length?: number }) {
  const { copy, copied } = useClipboard()
  const short = value.length > length ? `${value.slice(0, length)}…${value.slice(-6)}` : value
  return (
    <button
      type="button"
      className="mono inline-flex max-w-full items-center gap-1.5 text-left text-xs text-muted hover:text-ink"
      title={value}
      onClick={() => void copy(value)}
      aria-label={copied ? 'Hash copied' : `Copy hash ${value}`}
    >
      <span className="truncate">{short}</span>
      {copied ? (
        <Check size={12} className="shrink-0 text-teal" />
      ) : (
        <Copy size={12} className="shrink-0" />
      )}
    </button>
  )
}
