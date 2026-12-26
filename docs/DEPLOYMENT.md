# Public deployment preparation

This document covers the deployment-ready configuration for WorthIt. It does
not provision cloud resources or run a deployment.

## Recommended rollout

1. Deploy the `client/` directory to Vercel as a Vite project.
2. Deploy the `server/` Docker image to a Cloud Run service with one worker,
   at least 2 GiB RAM to start, and scale-to-zero enabled for the guest demo.
3. Keep the first release guest-only. It uses `POST /api/assess`, processes the
   image in memory, and does not require Neon Auth, PostgreSQL, or S3.
4. Add authenticated saved assessments only after the guest path is stable:
   configure Neon Auth, run the Alembic migrations, then enable S3 storage.

Cloud Run supplies the `PORT` environment variable. The production Dockerfile
uses it and starts exactly one Uvicorn worker because every worker loads both
model checkpoints. Do not add workers until a memory benchmark proves that the
selected service tier can support them.

On the local arm64 Docker runtime, the built image was about 3.16 GB, loaded
both checkpoints in about 39 seconds, and used about 284 MiB after model
initialization. A single neutral-image inference took about 27 seconds. Treat
these as smoke-test
observations rather than capacity guarantees: benchmark the target Cloud Run
architecture and keep at least 2 GiB available initially for TensorFlow/PyTorch
startup spikes, request buffers, and future model changes.

## Local verification

Run the unit and contract tests:

```bash
python3 -m pytest -q
cd client && npm ci && npm run build
```

Run a real checkpoint load and smoke inference in an environment with the
server dependencies installed:

```bash
python3 scripts/verify_model_runtime.py
```

Build the production API image and check the resolved Compose configuration:

```bash
docker build --file server/Dockerfile --tag worthit-api:local .
docker compose config
```

The model smoke test uses a deterministic neutral image to verify that both
checkpoints load and the combined inference path returns a structured result.
It is a runtime check, not an accuracy evaluation.

## Vercel configuration

Set the Vercel project root to `client/`. `client/vercel.json` defines:

- `npm ci` installation
- `npm run build`
- `dist` as the output directory
- SPA fallback to `index.html` for React Router routes

Required Vercel environment variables:

| Variable | Scope | Example | Secret |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | Browser build | `https://api.example.com` | No |
| `VITE_NEON_AUTH_URL` | Browser build, only when auth is enabled | `https://branch.neonauth.region.aws.neon.tech/database/auth` | No |

Only values prefixed with `VITE_` are bundled into browser JavaScript. Never
put database URLs, S3 keys, JWKS private keys, or provider API keys in Vercel
browser variables.

## Backend environment matrix

| Variable | Required for guest demo | Required for saved assessments | Notes |
| --- | --- | --- | --- |
| `PORT` | Cloud Run sets it | Cloud Run sets it | Defaults to `8000` locally |
| `WORTHIT_MODEL_DIR` | Yes | Yes | Use `/app/server/models` in the image |
| `WORTHIT_CORS_ORIGINS` | Yes | Yes | Comma-separated exact HTTPS Vercel origin(s) |
| `WORTHIT_MAX_UPLOAD_BYTES` | Yes | Yes | Keep at or below the intended edge limit |
| `WORTHIT_GUEST_RATE_LIMIT_REQUESTS` | Yes | Yes | Default `10` requests per window per key |
| `WORTHIT_GUEST_RATE_LIMIT_WINDOW_SECONDS` | Yes | Yes | Default `60` seconds |
| `WORTHIT_MAX_CONCURRENT_INFERENCES` | Yes | Yes | Default `1` per container |
| `WORTHIT_INFERENCE_QUEUE_TIMEOUT_SECONDS` | Yes | Yes | Default `30` seconds |
| `WORTHIT_YOLO_MODEL_VERSION` | Yes | Yes | Checkpoint metadata/version label |
| `WORTHIT_CNN_MODEL_VERSION` | Yes | Yes | Checkpoint metadata/version label |
| `WORTHIT_INFERENCE_VERSION` | Yes | Yes | API result version label |
| `NEON_AUTH_BASE_URL` | No | Yes | Backend-only Auth URL |
| `NEON_AUTH_JWKS_URL` | No | Yes | Backend-only public JWKS endpoint |
| `NEON_AUTH_ISSUER` / `NEON_AUTH_AUDIENCE` | No | Optional | Pin issuer/audience when provided by Neon |
| `DATABASE_URL` | No | Yes | Neon PostgreSQL connection string; keep secret |
| `WORTHIT_STORAGE_BACKEND` | No | Yes | Set `s3` for production persistence |
| `WORTHIT_S3_*` or `AWS_*` | No | Yes | S3 bucket, endpoint, region, and credentials; keep secret |

For a guest-only deployment, leave database and storage unset. The API will
still expose authenticated routes, but those routes return `503` until their
dependencies and Neon Auth settings are configured.

## Security and traffic controls

- The API validates image MIME type, decodes the image, caps upload bytes, and
  caps dimensions before inference.
- Guest requests use a bounded in-memory rate limiter and authenticated/guest
  inference calls share a per-container semaphore. Busy containers return
  `503` instead of accumulating unbounded inference work.
- The limiter uses the first `X-Forwarded-For` address when present. Cloud Run
  or the trusted edge must overwrite this header; do not forward an arbitrary
  client-supplied value through a custom proxy. Add a distributed edge limit
  before allowing multiple public instances.
- Set `WORTHIT_CORS_ORIGINS` to the exact Vercel origin. Do not use `*` for the
  public deployment policy.
- Keep S3 buckets private and use the existing short-lived presigned URLs only
  for authenticated, owner-scoped results.
- Use HTTPS, request timeouts, container concurrency limits, structured logs,
  and a spend/budget alert at the hosting edge. Do not log image contents,
  access tokens, database URLs, or S3 credentials.

## Migrations and saved assessments

After a disposable Neon branch is available, run the migration as a one-off
container command before enabling authenticated persistence:

```bash
docker run --rm \
  -e DATABASE_URL="$DATABASE_URL" \
  worthit-api:<immutable-digest> \
  alembic -c server/alembic.ini upgrade head
```

The migration chain is `0001_initial_schema` -> `0002_provider_neutral_users`
-> `0003_neon_auth_identity`. Take a database backup or branch before applying
to production, verify the current revision, and keep the previous image
available for rollback. Never edit an applied migration; add a new revision.

## Cloud Run handoff steps

The later cloud-operations task should:

1. Create or select the project, region, Artifact Registry repository, and
   billing budget with explicit owner approval.
2. Build and push this image from a trusted CI or local environment, recording
   the immutable image digest.
3. Create the service with `PORT=8000` supplied by Cloud Run, one worker,
   minimum 2 GiB RAM initially, bounded concurrency, HTTPS, and scale-to-zero.
4. Configure backend secrets through Secret Manager or the host's secret store.
5. Deploy Vercel with the API HTTPS URL and set the backend CORS origin to the
   resulting Vercel domain.
6. Run `/api/health`, a guest upload, invalid-upload cases, and rate-limit
   checks. Run migrations separately only when saved assessments are enabled.
7. Record logs, cold-start time, model-load time, peak memory, inference time,
   error rate, and spend alerts before public sharing.

No step above has been executed by this change.
