import { useCallback, useState } from 'react'

export function useClipboard() {
  const [copied, setCopied] = useState(false)
  const copy = useCallback(async (value: string) => {
    await navigator.clipboard.writeText(value)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1500)
  }, [])
  return { copy, copied }
}
