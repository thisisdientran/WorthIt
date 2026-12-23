import type { AssessmentResponse } from '../types'

// Intentionally isolated so this mock can be replaced with a FastAPI client later.
export async function assessScreen(_image: File | Blob): Promise<AssessmentResponse> {
  await new Promise((resolve) => setTimeout(resolve, 2600))
  return {
    id: `demo-${Date.now()}`, grade: 'Minor', cnnDamageScore: 0.18, yoloConfidence: 0.94,
    boundingBoxCoverage: 0.07, summary: 'A small area of surface damage was detected near the top-right corner.',
    demo: true, modelAgreement: 'high'
  }
}
