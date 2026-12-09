# Task Rules

## Project Status

Tasks are issues in [Project №34](https://github.com/users/DanilChizhikov/projects/34) with the Status field `Backlog`, `Todo`, `In Progress`, `Review`, `Done`. Change it with `scripts/project-status.sh`.

- Dependencies are native GitHub `Blocked by` relationships. Do not maintain dependencies in issue descriptions.
- The `project-readiness` workflow moves open issues between `Backlog` and `Todo`: an open blocker means `Backlog`; no open blockers means `Todo`. It preserves `In Progress`, `Review`, `Done`, closed issues and archived project items.
- Dependency changes are picked up every five minutes (GitHub scheduling may be delayed). Issue opening/closing/reopening and completion of `issue-status` also trigger synchronization.

- Taking a task: set `In Progress` before the first edit.

  ```sh
  ./scripts/project-status.sh -i <issue> -s 'In Progress'
  ```

- Opening its pull request: set `Review` right after `gh pr create`. The `issue-status` workflow also does this when a non-draft PR with a closing reference is opened; the manual call covers a missing `PROJECT_TOKEN` and draft PRs.

  ```sh
  ./scripts/project-status.sh -i <issue> -s Review
  ```

- `Done` and closing the issue belong to the `issue-status` workflow after the PR is merged into `develop` or `master`. Do not close issues or set `Done` manually.
- Taking several tasks at once: set all of them to `In Progress` together; each moves to `Review` with its own PR.

## Closing References

- The workflow reads `Closes #N`, `Fixes #N` and `Resolves #N` (any tense) from the PR description. `Refs #N` changes nothing.
- A PR merged into another feature branch of a stack does not close its issues. After the parent merges, GitHub retargets the PR to `develop`, and its own merge closes them.
