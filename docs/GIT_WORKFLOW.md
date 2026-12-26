# Git Workflow for WorthIt

This beginner-friendly guide describes the proposed team workflow. Replace `<issue>` and `<branch>` with your values. GitHub does not currently enforce these steps through a repository CI workflow.

## Inspect before acting

```bash
git branch --show-current
git status --short --branch
git log --oneline --decorate --graph -10
git diff
git diff --staged
```

The first command prints the current branch. Short status shows staged, unstaged, and untracked files. The log shows recent history. `git diff` shows unstaged edits; `git diff --staged` shows what the next commit contains. Run these before editing, committing, or switching branches.

## Create and switch branches

Start from an updated `main`:

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/123-crop-validation
```

Use `feature/`, `fix/`, `chore/`, or `research/`, followed by an issue number and short kebab-case description. Older Git versions can use `git checkout -b <branch>`. Do not develop directly on `main`.

## Move uncommitted work from main

If you edited `main` accidentally, inspect the changes, then create the branch:

```bash
git status --short --branch
git switch -c feature/123-crop-validation
git status
```

Uncommitted edits normally move with you. If switching is blocked, temporarily stash them:

```bash
git stash push -u -m "wip: move work to feature branch"
git switch -c feature/123-crop-validation
git stash pop
```

Resolve and inspect conflicts after `stash pop`. Do not use `git reset --hard` to solve this situation; it can remove work.

## Stage and make atomic commits

```bash
git diff
git add CONTRIBUTING.md docs/TEAM_ROLES.md docs/GIT_WORKFLOW.md
git status --short
git diff --staged
git commit -m "docs(workflow): add team and Git contribution guides"
```

Stage explicit paths when unrelated work may exist. An atomic commit contains one understandable change and leaves the project usable. Conventional Commit format is `<type>(optional-scope): <short description>`; common types include `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `build`, and `ci`.

## Push and upstream tracking

```bash
git push -u origin feature/123-crop-validation
git branch -vv
git status
```

The first push creates upstream tracking; later `git push` and `git pull` use it. Do not force-push a shared branch. If rewriting your own unpublished branch is approved, use `git push --force-with-lease`, not unguarded `--force`.

## Issues and pull requests

Open a GitHub Issue with the appropriate template before substantial work. Link the issue in the PR with `Closes #123` or the correct relationship. A PR should contain summary, scope, testing commands/results, screenshots for UI work, breaking changes, security considerations, and known limitations.

The templates in `.github/ISSUE_TEMPLATE/` and `.github/PULL_REQUEST_TEMPLATE.md` are workflow aids. They do not automatically enforce labels, checks, or CI.

## Review and corrections

Before requesting review:

```bash
git fetch origin
git diff origin/main...HEAD
git log --oneline origin/main..HEAD
```

Respond to each review comment with a correction, explanation, or follow-up issue. During review, correction commits preserve a useful trail:

```bash
# edit files, then:
git diff
git add path/to/changed-file
git commit -m "fix(server): validate assessment ownership"
git push
```

## Merge, squash merge, and rebase

- A merge commit preserves branch commits and adds a merge commit.
- A squash merge combines a PR into one commit on `main`; this is usually suitable for a small feature branch.
- A rebase replays commits on a new base and changes commit IDs. Use it only on a private branch or with explicit coordination.

The Tech Lead/project owner approves the merge. Do not merge your own PR without approval.

## Synchronize with main

```bash
git fetch origin
git status
git merge origin/main
```

Use merge when preserving branch history is preferable. For a private branch that should be linear:

```bash
git rebase origin/main
git push --force-with-lease
```

Rebase rewrites history and can disrupt anyone using the branch. Ask before rebasing a shared branch.

## Resolve merge conflicts

```bash
git status
```

Open conflicted files, resolve `<<<<<<<`, `=======`, and `>>>>>>>`, then:

```bash
git add path/to/resolved-file
git diff --staged
```

During a merge, run `git commit`. During a rebase, run:

```bash
git rebase --continue
```

Run relevant tests after resolution. To abandon an in-progress operation, use the matching command:

```bash
git merge --abort
git rebase --abort
```

Conflicts in `server/schemas.py`, client types, migrations, Compose files, or environment examples need cross-role review because they may change contracts or operations.

## Stash temporary work

```bash
git stash push -u -m "wip: assessment UI"
git stash list
git stash show --stat stash@{0}
git stash apply stash@{0}
git stash pop stash@{0}
```

`-u` includes untracked files. `apply` keeps the stash; `pop` applies and removes it. Stashes are local, so a WIP commit on a private branch is safer for important work.

## Use worktrees for independent workspaces

```bash
git worktree add ../WorthIt-frontend -b feature/123-crop-validation main
git worktree add ../WorthIt-backend feature/456-api-validation
git worktree list
```

Worktrees let simulated team members work in separate directories without switching or stashing. Each worktree needs a different branch. Remove only an unused worktree:

```bash
git worktree remove ../WorthIt-frontend
git worktree prune
```

Check its path and branch first; removal can remove uncommitted files.

## Revert versus reset

Use `git revert` for a pushed/shared commit. It creates a new undo commit:

```bash
git revert <commit-sha>
git push
```

Use `git reset` for private local history:

```bash
# Unstage while keeping edits:
git reset HEAD -- path/to/file

# Undo the last commit while keeping changes staged:
git reset --soft HEAD~1
```

`git reset --hard` discards tracked changes and is destructive. Confirm the exact target and obtain approval before using it when other work could be affected. Never replace a shared branch history with an unapproved force-push.

## Clean up branches

After a PR is merged:

```bash
git switch main
git pull --ff-only origin main
git branch -d feature/123-crop-validation
git fetch --prune
```

Deleting the remote branch also requires approval:

```bash
git push origin --delete feature/123-crop-validation
```

`git branch -d` protects unmerged work. `-D` bypasses that protection and should not be used casually.

## Recover common mistakes

Accidentally staged a file:

```bash
git restore --staged path/to/file
```

Accidentally committed on the wrong branch: preserve the commit first, then switch to the intended branch:

```bash
git switch -c feature/123-crop-validation
git switch main
```

If local edits or commits seem lost, inspect before changing anything:

```bash
git reflog --date=local -10
git fsck --no-reflogs --unreachable
```

Do not run cleanup commands while investigating. If a pull created an unexpected merge commit, inspect `git log --graph` and ask for review before resetting or force-pushing.
