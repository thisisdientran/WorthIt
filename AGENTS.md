# Engineering Guidelines

## Project
WorthIt - AI smartphone condition assessment.

## Stack
- Frontend: React, TypeScript, Vite, Tailwind
- Backend: Python, FastAPI
- ML: YOLOv8n, EfficientNetB0

## Code Quality
- Prefer simple, maintainable solutions.
- Follow existing project conventions.
- Reuse components and utilities.
- Avoid unnecessary dependencies.
- Maintain strict TypeScript type safety.
- Handle errors and edge cases explicitly.
- Separate UI, business logic and API services.

## Workflow
- Plan complex changes before implementation.
- Keep changes focused on the requested task.
- Run relevant tests, lint and build checks.
- Report changed files and unresolved issues.
- Never claim tests passed without running them.

## Safety
- Never expose API keys or credentials.
- Ask before destructive operations.
- Ask before committing, pushing or deploying.
- Do not modify trained model weights without approval.

## Learning
- Explain important architectural decisions.
- Highlight unfamiliar engineering concepts.
- Explain trade-offs rather than just writing code.