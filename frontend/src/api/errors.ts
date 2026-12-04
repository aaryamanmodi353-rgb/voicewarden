import { z } from 'zod'

const ProblemDetailsSchema = z.object({
  type: z.string().optional(),
  title: z.string().optional(),
  status: z.number().optional(),
  detail: z.string().optional(),
  instance: z.string().optional(),
  code: z.string().optional(),
  policy_version: z.string().optional(),
})

export type ProblemDetails = z.infer<typeof ProblemDetailsSchema>
export class ApiError extends Error {
  readonly title?: string
  readonly detail?: string
  readonly status?: number
  readonly type?: string
  readonly code?: string
  readonly policyVersion?: string

  constructor(problem: ProblemDetails, fallback: string) {
    super(problem.detail ?? fallback)
    this.name = 'ApiError'
    this.title = problem.title
    this.detail = problem.detail
    this.status = problem.status
    this.type = problem.type
    this.code = problem.code
    this.policyVersion = problem.policy_version
  }
}

export function isProblemDetails(value: unknown): value is ProblemDetails {
  return ProblemDetailsSchema.safeParse(value).success
}

export async function normalizeApiError(response: Response, body: unknown): Promise<ApiError> {
  if (isProblemDetails(body)) return new ApiError(body, response.statusText)
  let detail = response.statusText || 'The request could not be completed.'
  if (typeof body === 'string' && body.trim()) detail = body
  return new ApiError({ status: response.status, title: 'Request failed', detail }, detail)
}
