import { useEffect, useState } from 'react'

/** Detects the user preference that requests solid, non-transparent surfaces. */
export function useReducedTransparency() {
  const [reduced, setReduced] = useState(false)
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-transparency: reduce)')
    const sync = () => setReduced(media.matches)
    sync()
    media.addEventListener('change', sync)
    return () => media.removeEventListener('change', sync)
  }, [])
  return reduced
}
