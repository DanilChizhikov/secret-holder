# Commit Rules

## Message Format

- Single line, no body unless the reason for the change is not obvious from the diff.
- Lowercase, no trailing period.
- Starts with a past-tense verb: `added`, `fixed`, `updated`, `removed`, `migrated`, `refactored`.
- No Conventional Commits prefixes (`feat:`, `fix:`, `chore:`), no scopes, no emoji.
- Describes what changed from the user's point of view, not how: `added csv import and export`, not `added CsvImporter class and wired it into DI`.
- Keep it short: up to ~50 characters.

Examples:

```
added open upm button
fixed migration script
updated scroll views
removed detail pages
```

## Commit Scope

- One commit = one logical change. Do not mix unrelated changes (feature + formatting + refactoring) in one commit.
- Do not build or run tests per commit. Make all changes of the task, run one verification batch (see `AGENTS.md` → Build & Test Workflow), then split the verified changes into commits.
- Do not commit generated artifacts or local environments (`__pycache__/`, `.venv/`, `build/`, `dist/`, test and coverage caches).

## Pull Request Rules

- PR title and description must be written in English only.
- Do not mention QA in the PR title or description.
- The PR description must start with a short summary of what was done (2–3 sentences).
- Below the summary, provide a detailed description of the problem and how it was solved.
- Include a separate `Closes #<issue-number>` for each issue resolved by the PR; use `Refs #<issue-number>` for partial work. Verify closing references after creating or updating the PR.

### Stacked Pull Requests

- Determine the stack from commit ancestry, not branch names. Target each PR at its immediate base and describe only that layer's changes.
- Check existing open PRs before creating new ones and verify their bases and descriptions.

## Git Permissions

- Allowed: create local branches, switch branches, stage and commit changes, `git push`, create pull requests.
- Forbidden: merge pull requests. Merging is done only by the user.

## Token-Efficient Git Usage

- Summary first, details second: `git status --short`, `git diff --stat`, then `git diff -- <file>` only for the files you need. Never run `git diff` over the whole repository.
- Short history only: `git log --oneline -n 10`. Never use `git log -p` or `git log` without a limit.
- Do not re-verify: no `git show` or `git log` after a commit, the exit code is enough. Do not re-read diffs of files you just wrote.
- Commit in one command with explicit files: `git add <files> && git commit -m "..."`. No `git add -i`, no intermediate `git status` between staging and committing.

## No AI Traces

- No `Co-Authored-By` trailers, no `Generated with ...` lines, no session links, no mentions of AI tools or models.
- The same applies to PR titles and descriptions, branch names, code, tests, comments, docs and any other artifact in the repository.
- Commit author is the repository's configured git user. Never override author or committer.
