export type ConditionGrade = 'Intact' | 'Minor' | 'Moderate' | 'Severe' | 'Uncertain'

export interface BoundingBox {
  x1: number
  y1: number
  x2: number
  y2: number
  confidence: number
  class_id: number
  class_name: string
}

export interface AssessmentResponse {
  cnn: { damage_score: number; label: string; threshold: number }
  yolo: { confidence_threshold: number; detections: BoundingBox[]; count: number }
  bounding_box_coverage: number
  condition_grade: ConditionGrade
  experimental: boolean
  disclaimer: string
}

export interface UploadedImage { file: File; previewUrl: string }

export interface AssessmentInput {
  original: UploadedImage
  croppedFile: File
  croppedPreviewUrl: string
}
