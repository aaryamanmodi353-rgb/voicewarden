import { useSearchParams } from 'react-router-dom'

export function useUrlFilters() {
  const [params, setParams] = useSearchParams()
  const values = Object.fromEntries(params.entries())
  const setFilter = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    next.delete('cursor')
    setParams(next, { replace: true })
  }
  const clear = () => setParams({}, { replace: true })
  return { values, setFilter, clear }
}
