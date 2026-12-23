export type ConditionGrade = 'Intact' | 'Minor' | 'Moderate' | 'Severe' | 'Uncertain'

export interface AssessmentResponse {
  id: string
  grade: ConditionGrade
  cnnDamageScore: number
  yoloConfidence: number
  boundingBoxCoverage: number
  summary: string
  annotatedImageUrl?: string
  demo: boolean
  modelAgreement: 'high' | 'low'
}

export interface UploadedImage { file: File; previewUrl: string }
