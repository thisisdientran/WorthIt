import type { AssessmentResponse } from '../types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class AssessmentApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message)
    this.name = 'AssessmentApiError'
  }
}

export async function assessScreen(image: File | Blob, signal?: AbortSignal): Promise<AssessmentResponse> {
  const form = new FormData()
  form.append('file', image, image instanceof File ? image.name : 'screen-crop.jpg')

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}/api/assess`, { method: 'POST', body: form, signal })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new AssessmentApiError('The assessment service is unreachable. Check that the FastAPI server is running.')
  }

  const payload = await response.json().catch(() => null) as { detail?: string } | null
  if (!response.ok) throw new AssessmentApiError(payload?.detail ?? 'The assessment could not be completed.', response.status)
  return payload as AssessmentResponse
}
