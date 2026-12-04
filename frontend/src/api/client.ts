import createClient from 'openapi-fetch'
import type { paths } from './schema'
import { ApiError, normalizeApiError } from './errors'

export const api = createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? '' })

type FetchResult = { data?: unknown; error?: unknown; response: Response }

export async function unwrap<T>(result: FetchResult): Promise<T> {
  if (!result.response.ok) throw await normalizeApiError(result.response, result.error)
  if (result.data === undefined)
    throw new ApiError(
      { title: 'Empty response', status: result.response.status },
      'The server returned no data.',
    )
  return result.data as T
}

export async function fetchMetrics(): Promise<string> {
  const response = await fetch('/metrics', { headers: { Accept: 'text/plain' } })
  if (!response.ok) throw await normalizeApiError(response, await response.text())
  return response.text()
}
