# Contributing to WorthIt

WorthIt is an experimental smartphone screen-condition assessment tool. This guide complements [AGENTS.md](AGENTS.md), the [team roles](docs/TEAM_ROLES.md), and the [Git workflow](docs/GIT_WORKFLOW.md).

## Onboarding

1. Read this guide, [AGENTS.md](AGENTS.md), and the [README](README.md).
2. Check the current branch and working tree before editing:

   ```bash
   git branch --show-current
   git status --short --branch
   ```

3. Choose a GitHub issue and an appropriate role from [docs/TEAM_ROLES.md](docs/TEAM_ROLES.md).
4. Create a focused feature branch from an up-to-date `main` branch.
5. Keep credentials, model checkpoints, generated files, and unrelated work out of commits.

The three-person simulation uses Frontend Engineer, Backend Engineer, and ML & DevOps Engineer roles. Tech Lead / Reviewer is a review responsibility that Codex or the project owner may perform for each change.

## Development setup

### Prerequisites

- Python 3.12 recommended
- Node.js and npm
- Docker Desktop (optional, for the full local stack)
- Model files at `server/models/yolo_best.pt` and `server/models/cnn_best.keras`

### Backend

From the repository root:

```bash
python3 -m venv server/.venv
source server/.venv/bin/activate
python -m pip install -r server/requirements.txt
python -m uvicorn server.main:app --reload --port 8000
```

Verify the API:

```bash
curl http://127.0.0.1:8000/api/health
```

### Frontend

In a second terminal:

```bash
cd client
npm ci
npm run dev
```

The Vite development server normally runs at `http://localhost:5173`. Copy values from `.env.example` or `client/.env.example` into local, untracked environment files as needed. Never commit secrets.

### Full local stack

```bash
docker compose up --build
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

The first command starts the standard stack; the second adds development overrides and hot reload. Stop it with `docker compose down`. Do not add `-v` unless you intentionally want to remove local database and image volumes.

## Issue selection

Start with a GitHub Issue whenever possible. Select work with a clear outcome, acceptance criteria, and role owner. Use feature, bug, technical-task, or research/experiment templates as appropriate. Check related issues and dependencies before starting. Call out API, database, model, deployment, or security impact early.

## Branch naming

Create branches from `main` with a short type and issue number:

```text
feature/123-crop-validation
fix/456-assessment-timeout
chore/789-update-dev-docs
research/101-model-threshold-evaluation
```

Use lowercase kebab case. Keep one issue or cohesive change per branch. Do not develop directly on `main`.

## Conventional Commits

Use an imperative, lowercase subject:

```text
<type>(optional-scope): <short description>
```

Common types are `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `build`, and `ci`.

```text
feat(client): show assessment retry state
fix(server): reject oversized uploads
docs(workflow): document branch recovery
test(domain): cover uncertain condition grading
```

Keep commits atomic: one understandable change per commit, with the project in a usable state. Explain breaking changes in the body and PR, and use a `BREAKING CHANGE:` footer when appropriate.

## Pull request requirements

Before opening a PR:

- Link the issue with `Closes #123` or the appropriate relationship.
- Explain scope, testing, security implications, and known limitations.
- Include screenshots or recordings for user-facing changes.
- Confirm that no secrets, personal data, generated output, or unapproved model-weight changes are included.
- Document API, database, migration, configuration, model, and deployment impacts.
- Synchronize with `main` when the branch is materially behind it.

Keep PRs focused and reviewable. Split unrelated work into separate PRs.

## Testing and security requirements

Run checks matching the changed area and report exact commands and actual results. The repository currently provides these checks:

```bash
# Backend tests
source server/.venv/bin/activate
pytest -q

# Frontend TypeScript check and production build
cd client
npm run build
```

These are existing project commands. There is currently no configured repository lint script or CI workflow. Do not claim lint or CI passed unless such a check is actually run and configured. For database/API changes, run relevant integration/contract tests and verify migrations against a disposable PostgreSQL database where practical. For model experiments, record inputs, metrics, and limitations without modifying checked-in weights unless approved.

Security requirements:

- Keep API keys, tokens, passwords, private URLs, and local `.env` files untracked.
- Do not put secrets or personal images in issues, PRs, logs, or test fixtures.
- Preserve upload validation, authentication, authorization, CORS, and signed-storage boundaries.
- Treat model output as decision support, not a warranty or diagnostic claim.
- Report suspected vulnerabilities privately to the project owner.

## Definition of Done

- Issue acceptance criteria are met.
- Assigned role and Tech Lead / Reviewer responsibilities are satisfied.
- Changes stay within ownership boundaries and existing conventions.
- Relevant automated checks and manual verification have been run and their actual results recorded.
- Tests, contracts, migrations, configuration, documentation, and screenshots are updated when applicable.
- Security, privacy, failure states, and rollback/recovery considerations have been reviewed.
- The PR is focused, linked to its issue, reviewable, and free of secrets or unrelated changes.
- Review feedback is resolved, or a follow-up issue is recorded.
