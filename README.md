# WorthIt

WorthIt is an experimental smartphone screen condition assessment tool. A user uploads a photo, crops the screen area, and receives a structured assessment based on two computer-vision models: a YOLOv8n detector for visible damage regions and an EfficientNetB0 classifier for overall damage likelihood.

The project was built to make a common secondhand-device question easier to investigate: is a screen visibly intact, lightly damaged, or in need of closer inspection? WorthIt is a decision-support prototype, not a diagnostic or warranty system.

The model design and evaluation are documented in the accompanying research paper, [*Screen Quality Assessment: Finding Smartphone Screen Cracks with YOLOv8 and EfficientNetB0*](https://drive.google.com/file/d/1pCgv_ceol4Ve8D9NA9Kbs43AIlNmeyms/view?usp=sharing), by Nishanth Nagesh and Dien Tran. The paper describes the training data, preprocessing, dual-model inference pipeline, grading rules, and experimental limitations summarized below.

## Contribution guides

- [Contributing](CONTRIBUTING.md) — onboarding, setup, issues, branches, PRs, testing, and Definition of Done.
- [Team roles](docs/TEAM_ROLES.md) — simulated engineering ownership and cross-role collaboration.
- [Git workflow](docs/GIT_WORKFLOW.md) — beginner-friendly branching, review, synchronization, recovery, and safety guidance.
- [Deployment preparation](docs/DEPLOYMENT.md) — Vercel, Cloud Run compatibility, runtime variables, security controls, and rollout steps.

## Features

- Responsive React/Vite interface for uploading a smartphone photo.
- Client-side crop, zoom, rotation, and reset controls.
- Multipart upload of the cropped image to a FastAPI REST endpoint.
- YOLO bounding-box visualization with per-detection confidence and crack count.
- EfficientNetB0 CNN damage score and threshold label.
- Rule-based condition grades: `Intact`, `Minor`, `Moderate`, `Severe`, and `Uncertain`.
- Explicit loading, retry, validation, unavailable-service, and uncertain-result states.
- Downloadable JSON assessment report.
- Guest processing is in-memory; authenticated V3 assessments persist metadata and images through the configured storage adapter.
- Experimental-use disclaimer and a clear explanation that bounding-box coverage is not cracked-pixel coverage.

## Demo & screenshots

The public guest demo is deployed with Vercel and Cloud Run:

- **Frontend:** [worthit-sigma-seven.vercel.app](https://worthit-sigma-seven.vercel.app)
- **Backend health:** [worthit-api-wusclep5ya-as.a.run.app/api/health](https://worthit-api-wusclep5ya-as.a.run.app/api/health)

The deployed frontend uses the Cloud Run API and has Vercel Authentication
disabled so guest users can access the assessment flow. The backend was
verified with a real image upload and returned a successful assessment. This
deployment is guest-only: assessments are processed in memory and are not
persisted.

The following placeholders are intended to be replaced with committed screenshots:

<!-- TODO: Add screenshots under docs/screenshots/ when available. -->

| Screen | Screenshot |
| --- | --- |
| Landing page | `docs/screenshots/landing.png` |
| Upload and crop flow | `docs/screenshots/crop.png` |
| Assessment result | `docs/screenshots/results.png` |

### Production guest deployment

The current production deployment uses:

- Vercel for the React/Vite frontend.
- Google Cloud Run for the FastAPI inference backend in `asia-southeast1`.
- One vCPU, 2 GiB memory, request-based billing, concurrency `1`, minimum
  instances `0`, and maximum instances `1`.
- A startup probe at `/api/health` and a 120-second request timeout to allow
  for model loading and inference.
- Exact-origin CORS for `https://worthit-sigma-seven.vercel.app`.
- Guest rate limiting, a 10 MB upload limit, and one inference at a time per
  container.

The deployment has a $3 Cloud Run budget cap, a $5 project-wide alerts-only
budget, and Artifact Registry cleanup policies for old images. Neon Auth,
PostgreSQL persistence, and S3-compatible image storage are not enabled yet.
See [Deployment preparation](docs/DEPLOYMENT.md) for configuration details and
the future authenticated rollout.

## Tech stack

### Frontend

- React 18 with TypeScript
- Vite
- Tailwind CSS and custom CSS design system
- React Router
- `react-easy-crop`
- Lucide React icons

### Backend

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic response schemas
- Pillow for image validation and RGB conversion
- NumPy for preprocessing and bounding-box coverage

### Machine learning

- Ultralytics YOLOv8n detection model
- TensorFlow/Keras EfficientNetB0 classifier
- PyTorch and TorchVision runtime dependencies
- Custom trained checkpoints in `server/models/`

### Development tools

- Jupyter/Google Colab notebooks for data preparation and experiments
- Pytest unit tests for preprocessing and grading
- npm build pipeline with TypeScript checking

## System architecture

```mermaid
flowchart LR
    U[User] --> FE[React + TypeScript client]
    FE --> C[Client-side crop and JPEG conversion]
    C -->|multipart/form-data: file| API[FastAPI REST API]
    API --> V[Image validation and RGB conversion]
    V --> YOLO[YOLOv8n detector]
    V --> CNN[EfficientNetB0 classifier]
    YOLO --> BOX[Bounding boxes, confidences, crack count]
    CNN --> SCORE[CNN damage score]
    BOX --> COVER[Union bounding-box coverage]
    SCORE --> GRADE[Rule-based grading]
    COVER --> GRADE
    BOX --> RESP[Structured JSON response]
    SCORE --> RESP
    GRADE --> RESP
    RESP --> FE
```

The backend loads both models once during FastAPI startup. Guest requests are processed in memory. Authenticated V3 requests persist assessment metadata in PostgreSQL and store images through a configurable private storage adapter. Authentication uses Neon Managed Better Auth; local filesystem storage remains the default development storage and S3-compatible storage is available for production.

## Machine learning approach

### YOLOv8n detection

The custom YOLOv8n model detects visible crack/damage regions and returns bounding boxes, class IDs, class names, and confidence scores. The backend uses the existing inference confidence threshold of `0.25`.

The paper reports that the model was fine-tuned from COCO-pretrained YOLOv8n weights on a Roboflow-exported cracked-screen dataset: 930 training images, 40 validation images, and 36 test images. Training used 640px images and a 30-epoch run. The resulting checkpoint is loaded from `server/models/yolo_best.pt`.

YOLOv8n performs detection in one pass by extracting multi-scale visual features and predicting crack boxes without anchor-based detection heads. Non-maximum suppression removes duplicate detections. The model was optimized with AdamW and the YOLOv8 combination of box regression, classification, and distribution focal losses.

### EfficientNetB0 classification

The classifier uses an ImageNet-pretrained EfficientNetB0 backbone with its convolutional base frozen during training, followed by:

- Global average pooling
- Dense layer with 128 units and ReLU activation
- Dropout of `0.3`
- One sigmoid output for intact/damaged classification

The paper describes training on the Kaggle sample with 49 training images, 11 validation images, and 11 test images. The inference path converts the image to RGB, resizes it to `224×224`, converts it to `float32`, and adds a batch dimension. It deliberately does not add external normalization because the saved EfficientNet model includes its own input rescaling behavior.

The existing CNN threshold is preserved: a score `>= 0.5` is labeled `Damaged`; a score below `0.5` is labeled `Intact`.

### Rule-based condition grading

The backend preserves the notebook’s grading rules:

| Condition | Rule |
| --- | --- |
| `Intact` | CNN score `< 0.5` and zero YOLO detections |
| `Uncertain` | CNN score `< 0.5` or zero YOLO detections, but not both |
| `Minor` | Both signals indicate damage and coverage `< 0.10` |
| `Moderate` | Both signals indicate damage and coverage `>= 0.10` but `< 0.35` |
| `Severe` | Both signals indicate damage and coverage `>= 0.35` |

Coverage is calculated as the union of clipped YOLO rectangles divided by image area. It is an estimate of the area inside detection boxes, not the percentage of pixels that are actually cracked.

## Model performance

The following figures are reported in the research paper and checked-in notebooks. They are dataset-specific experiment results, not production guarantees.

### YOLOv8n test evaluation

The YOLO notebook reports evaluation on a 36-image test split:

- Precision: approximately `0.998`
- Recall: `1.000`
- mAP@50: `1.000`
- mAP@50–95: `0.9020`

The training dataset used 930 training images and 40 validation images in the recorded run. These results should be interpreted cautiously because the test set is small and may not represent real-world phone photos.

### EfficientNetB0 held-out test

The CNN notebook reports results on an 11-image held-out test split:

- Test loss: `0.2427`
- Test accuracy: `0.9091`
- Intact: precision `1.00`, recall `0.83`, F1 `0.91`, support `6`
- Damaged: precision `0.83`, recall `1.00`, F1 `0.91`, support `5`

### External check

The paper reports that YOLOv8n detected damage in `11 of 95` images from the external Broken Interfaces dataset. This result is an external detection count, not a complete precision, recall, or mAP evaluation because per-image prediction outputs were not retained for analysis.

### Interpretation and limitations

The paper highlights several reasons not to treat these results as production accuracy:

- The held-out splits are small, and possible similarity or duplication within the source data was not fully verified for the Roboflow split.
- External smartphone images differ in screen content, lighting, camera angle, and background from the training images, creating domain shift.
- YOLO bounding boxes can cover most of a display even when the visible crack occupies a much smaller area. WorthIt therefore reports bounding-box coverage as a grading signal, not as a percentage of cracked pixels.
- The classifier and detector can disagree; WorthIt reports `Uncertain` rather than forcing a condition grade in that case.
- More diverse data, saved external prediction outputs, false-positive analysis, threshold validation, and segmentation-based damage measurement remain future work.

## Project structure

Generated files, virtual environments, dependency folders, caches, and build output are excluded here.

```text
WorthIt/
├── client/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   ├── tsconfig*.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── main.tsx
│       ├── styles.css
│       ├── types.ts
│       ├── vite-env.d.ts
│       └── services/
│           └── assessmentApi.ts
├── notebooks/
│   ├── 01 _ Data Prep.ipynb
│   ├── 02_YOLO_Training.ipynb
│   ├── 03_CNN_classification.ipynb
│   └── 04_Demo.ipynb
├── server/
│   ├── __init__.py
│   ├── config.py
│   ├── domain.py
│   ├── main.py
│   ├── models_runtime.py
│   ├── preprocessing.py
│   ├── requirements.txt
│   ├── schemas.py
│   └── models/
│       ├── cnn_best.keras
│       └── yolo_best.pt
├── tests/
│   ├── test_domain.py
│   └── test_preprocessing.py
├── .gitignore
└── README.md
```

## Getting started

### Prerequisites

- macOS, Linux, or another supported Python environment
- Python 3.12 recommended for the current backend environment
- Node.js and npm
- The trained model checkpoints described below

### Model checkpoint setup

The backend expects these exact files:

```text
server/models/yolo_best.pt
server/models/cnn_best.keras
```

The repository’s `.gitignore` ignores common model extensions for newly added files. In the current checkout, these two checkpoint files are present under `server/models/`. If they are missing from another checkout, obtain the trained artifacts from the project owner or the Google Drive/Colab training workspace used by the notebooks, then copy them to the paths above. There is currently no automated checkpoint download script or published release URL.

Do not rename, retrain, or modify the checkpoints when setting up the backend.

### Backend setup

From the repository root:

```bash
python3 -m venv server/.venv
source server/.venv/bin/activate
python -m pip install -r server/requirements.txt
```

Start the API from the repository root so that `server.main` is imported as a package module:

```bash
source server/.venv/bin/activate
python -m uvicorn server.main:app --reload --port 8000
```

On Apple Silicon, if TensorFlow needs the local runtime workaround used during development, set these variables before startup:

```bash
export TF_ENABLE_ONEDNN_OPTS=0
export TF_NUM_INTRAOP_THREADS=1
export TF_NUM_INTEROP_THREADS=1
python -m uvicorn server.main:app --reload --port 8000
```

Verify the API:

```bash
curl http://127.0.0.1:8000/api/health
```

### Frontend setup

In a second terminal:

```bash
cd client
npm install
npm run dev
```

The frontend uses `http://localhost:8000` by default. To point it at another API origin, create `client/.env.local`:

```bash
VITE_API_BASE_URL=http://localhost:8000
```

Build the production bundle with:

```bash
npm run build
```

### Tests

From the repository root with the backend virtual environment active:

```bash
python -m pytest -q
```

The current tests cover grading boundaries, union bounding-box coverage, and CNN preprocessing shape/dtype behavior.

### Docker Compose quick start

Docker Compose runs PostgreSQL, the FastAPI server, and the React client. The local Compose stack mounts model checkpoints read-only for easy iteration; the production API image includes the tracked checkpoints so a deployment is reproducible.

Prerequisites:

- Docker Desktop or Docker Engine with Compose v2
- `server/models/yolo_best.pt`
- `server/models/cnn_best.keras`

Copy the example environment file and start the production-style local stack:

```bash
cp .env.example .env
docker compose up --build
```

Open `http://localhost:8080`. The browser calls the API at `http://localhost:8000`; the Docker-only hostname `server` is not exposed to browser JavaScript. Guest assessment works without Neon credentials. Authenticated V3 mode requires the public `VITE_NEON_AUTH_URL` in the frontend environment and `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL`, and optionally `NEON_AUTH_ISSUER`/`NEON_AUTH_AUDIENCE` in the backend environment.

Run the database migration in a one-off server container:

```bash
docker compose run --rm server alembic -c server/alembic.ini upgrade head
```

For hot reload during development:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

The development client is available at `http://localhost:5173` and the API at `http://localhost:8000`. Source directories are mounted into the containers; PostgreSQL data and local assessment images use named persistent volumes.

Stop containers without deleting data:

```bash
docker compose down
```

The original virtual-environment and npm startup commands above remain supported. Do not use `docker compose down -v` unless you intentionally want to remove the PostgreSQL and assessment-image volumes.

### Neon Auth configuration

WorthIt uses Neon Managed Better Auth with Neon’s official Supabase-compatible adapter. The frontend calls `signUp`, `signInWithPassword`, `getSession`, `onAuthStateChange`, and `signOut` through Neon; application data continues to flow through FastAPI.

For local development, configure `client/.env.local` with the branch Auth URL:

```bash
VITE_NEON_AUTH_URL=https://your-branch.neonauth.region.aws.neon.tech/database/auth
VITE_API_BASE_URL=http://localhost:8000
```

Configure the backend values in `.env` or the server environment:

```bash
NEON_AUTH_BASE_URL=https://your-branch.neonauth.region.aws.neon.tech/database/auth
NEON_AUTH_JWKS_URL=https://your-branch.neonauth.region.aws.neon.tech/database/auth/.well-known/jwks.json
NEON_AUTH_ISSUER=https://your-branch.neonauth.region.aws.neon.tech
# Optional override; blank validates the audience against the Neon issuer origin:
NEON_AUTH_AUDIENCE=
```

The backend validates the Neon JWKS signature, issuer origin, subject, expiration, and configured audience. If `NEON_AUTH_ISSUER` is blank, it derives the issuer origin from `NEON_AUTH_BASE_URL` because Neon’s JWT issuer omits the database `/auth` path. It stores identity as the `(auth_issuer, auth_subject)` pair, so application users remain independent of Neon’s `neon_auth` tables.

Existing Supabase password hashes cannot be imported into Neon Auth because the hashing algorithms differ. Users must register again or use a supported OAuth flow.

### Private image storage

WorthIt uses `LocalFilesystemStorage` during local development and `S3CompatibleStorage` for production object storage. Set `WORTHIT_STORAGE_BACKEND=local` or `WORTHIT_STORAGE_BACKEND=s3` on the backend. The S3 adapter uses boto3, supports Neon Object Storage and other S3-compatible providers, and requires path-style addressing for Neon.

Configure the production adapter with `WORTHIT_S3_BUCKET`, `WORTHIT_S3_ENDPOINT_URL`, `WORTHIT_S3_REGION`, `WORTHIT_S3_ACCESS_KEY_ID`, and `WORTHIT_S3_SECRET_ACCESS_KEY`. Neon also provides equivalent `AWS_ENDPOINT_URL_S3`, `AWS_REGION`, `AWS_ACCESS_KEY_ID`, and `AWS_SECRET_ACCESS_KEY` variables; the adapter accepts those as fallbacks. Keep the bucket private and keep all credentials on the FastAPI server.

Assessment image URLs are generated only after the backend verifies the authenticated owner and are short-lived presigned GET URLs. Local images are served through an authenticated FastAPI route. Guest assessments are processed in memory and are not stored.

## API documentation

### `GET /api/health`

Returns service and model-loading status.

Example:

```bash
curl http://127.0.0.1:8000/api/health
```

Response shape:

```json
{
  "status": "ok",
  "models_loaded": true
}
```

### `POST /api/assess`

Accepts one image as a multipart form field named `file`.

```bash
curl -X POST http://127.0.0.1:8000/api/assess \
  -F "file=@/path/to/screen-crop.jpg"
```

Response shape:

```json
{
  "cnn": {
    "damage_score": 0.72,
    "label": "Damaged",
    "threshold": 0.5
  },
  "yolo": {
    "confidence_threshold": 0.25,
    "count": 1,
    "detections": [
      {
        "x1": 10.0,
        "y1": 20.0,
        "x2": 60.0,
        "y2": 80.0,
        "confidence": 0.91,
        "class_id": 0,
        "class_name": "crack"
      }
    ]
  },
  "bounding_box_coverage": 0.30,
  "condition_grade": "Moderate",
  "experimental": true,
  "disclaimer": "Experimental assessment for informational use only. Bounding-box coverage is not a measurement of cracked pixels."
}
```

The numeric values above illustrate the response shape; values vary by input image. The API also returns `400` for invalid images, `413` for files over 10 MB or dimensions over `4096×4096`, `415` for unsupported media types, `503` if models are unavailable, and `500` for inference failures.

## Limitations & future improvements

- **Domain shift:** The training data does not cover every phone model, camera, screen protector, crack type, or repair condition.
- **Lighting and glare:** Reflections, low light, motion blur, and oblique angles can reduce detection and classification reliability.
- **Backgrounds and framing:** The current flow assumes the user can crop the screen area accurately. Background clutter and partial screens may affect both models.
- **Bounding-box coverage:** Coverage measures the union of rectangular detector regions. It is not a pixel-level crack mask and should not be described as the percentage of cracked pixels.
- **Small evaluation sets:** The reported CNN test split contains 11 images and the YOLO test split contains 36 images; broader, stratified evaluation is needed.
- **External evaluation:** The notebook’s external CNN check needs ground-truth label comparison before it can support a valid recall claim.
- **No hidden defect detection:** The system cannot assess dead pixels, touch failures, internal damage, display uniformity, or device functionality.

Potential next steps:

- Add a properly labeled, held-out real-world evaluation set.
- Calibrate confidence scores and define uncertainty thresholds using validation data.
- Replace rectangular coverage with crack segmentation masks for pixel-level damage analysis.
- Add image-quality checks for blur, glare, framing, and screen visibility.
- Add automated API contract tests between the client and FastAPI response schema.
- Add a reproducible experiment configuration and model metadata manifest.

## Acknowledgments & references

- **Broken Interface Dataset:** The MHCI `broken-interfaces` dataset provides broken smartphone display photos, display crops, annotations, and overlays. The repository describes it as supplemental material for the CHI'14 paper “Broken Display = Broken Interface?” and licenses it under CC BY 4.0. [Dataset repository](https://github.com/MHCI/broken-interfaces)
- **Cracked/intact smartphone images:** The CNN notebook downloads the Kaggle dataset `axondata/cracked-and-intact-smartphone-images-dataset`. [Kaggle dataset](https://www.kaggle.com/datasets/axondata/cracked-and-intact-smartphone-images-dataset)
- **Roboflow detection dataset:** The YOLO notebook uses the Roboflow-exported cracked-screen dataset referenced in its `data.yaml` metadata. [Dataset URL](https://universe.roboflow.com/detection-bc2gz/cracked-screen-vvrtv/dataset/1)
- **Ultralytics YOLOv8:** YOLOv8 provides the detection architecture and training/inference tooling. [YOLOv8 documentation](https://docs.ultralytics.com/models/yolov8)
- **EfficientNet:** The CNN uses Keras `EfficientNetB0` with ImageNet initialization. [TensorFlow EfficientNetB0 API](https://www.tensorflow.org/api_docs/python/tf/keras/applications/EfficientNetB0)
- **EfficientNet research:** Tan and Le, “EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks,” ICML 2019. [Proceedings](https://proceedings.mlr.press/v97/tan19a.html)

The project is licensed under the [MIT License](LICENSE). Review the licensing
requirements of the datasets and Ultralytics YOLOv8 before publishing or
commercializing derived artifacts.
