import { useEffect } from 'react'

export function useHotkeys(shortcut: string, onTrigger: () => void) {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const parts = shortcut.toLowerCase().split('+')
      const key = parts.at(-1)
      const command = parts.includes('mod') && (event.metaKey || event.ctrlKey)
      const matches = key === event.key.toLowerCase() && (parts.includes('mod') ? command : true)
      if (matches && !event.repeat) {
        event.preventDefault()
        onTrigger()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [shortcut, onTrigger])
}
