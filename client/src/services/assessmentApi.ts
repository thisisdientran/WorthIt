import type { AssessmentDetail, AssessmentListResponse, AssessmentResponse, Feedback, FeedbackInput } from '../types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class AssessmentApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message)
    this.name = 'AssessmentApiError'
  }
}

export async function assessScreen(image: File | Blob, signal?: AbortSignal, accessToken?: string): Promise<AssessmentResponse> {
  const form = new FormData()
  form.append('file', image, image instanceof File ? image.name : 'screen-crop.jpg')

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${accessToken ? '/api/assessments' : '/api/assess'}`, { method: 'POST', body: form, signal, ...(accessToken ? { headers: { Authorization: `Bearer ${accessToken}` } } : {}) })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new AssessmentApiError('The assessment service is unreachable. Check that the FastAPI server is running.')
  }

  const payload = await response.json().catch(() => null) as { detail?: string } | null
  if (!response.ok) throw new AssessmentApiError(payload?.detail ?? 'The assessment could not be completed.', response.status)
  return payload as AssessmentResponse
}

async function authenticatedRequest<T>(path: string, accessToken: string, options: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: { Authorization: `Bearer ${accessToken}`, ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...options.headers },
    })
  } catch {
    throw new AssessmentApiError('The WorthIt API is unreachable. Check that the FastAPI server is running.')
  }
  const payload = await response.json().catch(() => null) as { detail?: string } | T | null
  if (!response.ok) {
    const detail = payload && typeof payload === 'object' && 'detail' in payload ? payload.detail : undefined
    throw new AssessmentApiError(typeof detail === 'string' ? detail : 'The request could not be completed.', response.status)
  }
  return payload as T
}

export function listAssessments(accessToken: string, params: { condition?: string; page?: number; pageSize?: number } = {}) {
  const query = new URLSearchParams({ page: String(params.page ?? 1), page_size: String(params.pageSize ?? 50) })
  if (params.condition) query.set('condition', params.condition)
  return authenticatedRequest<AssessmentListResponse>(`/api/assessments?${query}`, accessToken)
}

export function getAssessment(id: string, accessToken: string) {
  return authenticatedRequest<AssessmentDetail>(`/api/assessments/${encodeURIComponent(id)}`, accessToken)
}

export function deleteAssessment(id: string, accessToken: string) {
  return authenticatedRequest<void>(`/api/assessments/${encodeURIComponent(id)}`, accessToken, { method: 'DELETE' })
}

export function createFeedback(id: string, input: FeedbackInput, accessToken: string) {
  return authenticatedRequest<Feedback>(`/api/assessments/${encodeURIComponent(id)}/feedback`, accessToken, { method: 'POST', body: JSON.stringify(input) })
}

export function getFeedback(id: string, accessToken: string) {
  return authenticatedRequest<Feedback>(`/api/assessments/${encodeURIComponent(id)}/feedback`, accessToken)
}
