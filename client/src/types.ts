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

export interface AssessmentDetail extends AssessmentResponse {
  id: string
  image_url: string | null
  image_width: number
  image_height: number
  crack_count: number
  yolo_model_version: string
  cnn_model_version: string
  inference_version: string
  created_at: string
  updated_at: string
}

export interface AssessmentListResponse {
  items: AssessmentDetail[]
  page: number
  page_size: number
  total: number
}

export interface Feedback {
  id: string
  assessment_id: string
  rating: number | null
  was_accurate: boolean | null
  comment: string | null
  created_at: string
  updated_at: string
}

export interface FeedbackInput {
  rating?: number
  was_accurate?: boolean
  comment?: string
}

export interface UploadedImage { file: File; previewUrl: string }

export interface AssessmentInput {
  original: UploadedImage
  croppedFile: File
  croppedPreviewUrl: string
}
