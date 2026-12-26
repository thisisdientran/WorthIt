# WorthIt Team Roles

This is a proposed three-person engineering simulation. Roles define ownership and review boundaries, not silos. When a change crosses a boundary, the owning role designs it with affected roles and the Tech Lead / Reviewer confirms the final contract.

## Role overview

| Role | Primary ownership | Deliverables |
| --- | --- | --- |
| Frontend Engineer | `client/` UI and client API integration | React/TypeScript changes, accessible states, build results, screenshots |
| Backend Engineer | FastAPI, domain logic, persistence, migrations, server tests | API behavior, schemas, validation, database changes, pytest coverage |
| ML & DevOps Engineer | Models, notebooks, containers, runtime configuration, operations | Reproducible experiments, Docker/Compose changes, serving integration, runbooks |
| Tech Lead / Reviewer | Cross-cutting design, quality, contracts, release readiness | Decisions, reviews, risk checks, acceptance verification |

## Frontend Engineer

### Responsibilities and ownership

- Own `client/src/`: React pages, styles, routing, auth UI, types, and API services.
- Own frontend packaging/configuration: `client/package.json`, `client/tsconfig*.json`, Vite/Tailwind/PostCSS config, `client/Dockerfile`, and `client/nginx.conf` for frontend-specific changes.
- Treat `client/src/types.ts` and `client/src/services/assessmentApi.ts` as consumers of the server contract.

### Deliverables and boundaries

- Implement loading, success, empty, validation, unavailable-service, retry, and uncertain-result states as applicable.
- Keep UI type-safe, accessible, and responsive.
- Run `cd client && npm run build` and include manual verification/screenshots for visual work.
- Request Backend review before changing request/response fields, status codes, auth assumptions, upload limits, or error semantics.
- Request ML & DevOps review before changing runtime variables, container ports, asset paths, or model-result presentation.
- Do not change migrations, model weights, or infrastructure defaults to work around an undocumented contract.

## Backend Engineer

### Responsibilities and ownership

- Own API and service behavior in `server/main.py`, `server/assessment_service.py`, `server/domain.py`, `server/schemas.py`, `server/preprocessing.py`, `server/auth.py`, and `server/storage.py`.
- Own persistence in `server/db/` and `server/migrations/`, including Alembic sequencing and constraints.
- Own backend tests in `tests/`, coordinating when tests need models, containers, or external services.

### Deliverables and boundaries

- Define explicit schemas, validation, authorization, errors, and compatibility notes.
- Add unit and integration/contract tests; run `pytest -q`.
- Document migration and rollback considerations.
- Notify Frontend before changing fields, status codes, multipart formats, auth behavior, or errors.
- Notify ML & DevOps before changing inference, model loading, environment variables, health checks, storage, or dependencies.
- Do not edit model checkpoints or deployment files as a shortcut for server behavior.

## ML & DevOps Engineer

### Responsibilities and ownership

- Own experiments in `notebooks/` and model-serving assumptions in `server/models_runtime.py`.
- Own containers and local-stack workflows in `Dockerfile` files, `docker-compose.yml`, and `docker-compose.dev.yml`.
- Own cross-stack runtime/dependency changes in `server/requirements.txt`, package configuration, and environment-variable documentation.
- Treat `server/models/` as controlled artifacts. Do not modify, replace, or retrain weights in routine changes without project-owner approval.

### Deliverables and boundaries

- Record experiment method, dataset provenance, configuration, metrics, and limitations.
- Document container health checks, resource needs, environment variables, and rollback.
- Verify model loading/inference changes and affected Docker/Compose paths.
- Coordinate with Backend before changing inference output, thresholds, model paths, health endpoints, upload limits, storage, or dependencies.
- Coordinate with Frontend before changing displayed labels, confidence semantics, or client environment variables.
- Never commit secrets, private datasets, generated volumes, or unapproved weights.

## Tech Lead / Reviewer

### Responsibilities and ownership

- Confirm issue scope, role assignment, architecture, acceptance criteria, and Definition of Done.
- Review API compatibility, data integrity, security, privacy, observability, and operational recovery.
- Decide unresolved trade-offs and merge readiness; this does not replace subject-matter review.
- Keep contribution documentation and templates aligned with actual repository behavior.

### Deliverables and boundaries

- Provide review comments with required corrections and risks.
- Record material API, schema, model, infrastructure, or security decisions.
- Verify that reported commands and test results are real and sufficient.
- Do not approve ownership bypasses, hidden failures, secrets, or unapproved weight changes.
- Do not expand issue scope during review without documenting and agreeing to it.

## Cross-role procedures

### Shared API contracts

1. Backend defines the contract in `server/schemas.py`, route behavior, status codes, and tests.
2. Frontend updates `client/src/types.ts`, the relevant service, and user states.
3. Both roles agree on compatibility, errors, authentication, upload limits, and rollout order.
4. Tech Lead reviews the contract and requires a contract test or documented verification.
5. The PR lists every consumer that must be deployed together.

### Database changes

1. Backend documents the data-model reason, tables, constraints, indexes, and rollback plan.
2. Add an ordered Alembic migration under `server/migrations/versions/`; never edit an applied migration.
3. Test against disposable PostgreSQL and run relevant ownership/integration tests.
4. Confirm API and frontend compatibility for new, renamed, nullable, or removed fields.
5. Tech Lead reviews data safety, privacy, compatibility, and recovery.

### Infrastructure changes

1. ML & DevOps documents variables, ports, volumes, health checks, resources, and rollback.
2. Keep local defaults non-secret; update `.env.example` and setup docs when variables change.
3. Verify affected Docker/Compose paths and health checks. Do not call local verification a production check.
4. Obtain Backend/Frontend review when runtime behavior, CORS, auth, storage, API, or client configuration changes.
5. Tech Lead reviews least privilege, secret handling, persistence, and recovery.

### Cross-role dependencies

Record the owner, affected roles, contract changes, dependency order, verification commands, and unresolved risks in the issue or PR. If another role must decide a contract, stop at that boundary and request the decision rather than inventing an undocumented temporary interface.
