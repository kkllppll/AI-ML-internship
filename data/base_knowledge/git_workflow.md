# Git Workflow

## Section 1: What Version Control Solves

Version control systems like Git track changes to files over time, allowing multiple people to collaborate on the same codebase without overwriting each other's work. Every change is recorded as a commit — a snapshot of the project at a point in time, with a message explaining what changed and why. Unlike simply keeping multiple copies of a project folder, Git tracks changes at a fine granularity (line by line) and lets teams merge independent lines of work back together automatically in most cases.

## Section 2: Branching

A branch is an independent line of development that diverges from a main codebase, allowing work on a feature or fix without affecting the stable version of the project. In Git, branches are lightweight — creating one is nearly instant because it's just a pointer to a commit, not a full copy of the repository. Common branching strategies include trunk-based development (short-lived branches merged frequently into `main`) and Git Flow (longer-lived `develop`, `feature`, `release`, and `hotfix` branches), each suited to different team sizes and release cadences.

## Section 3: Stacked Branches

A stacked branch workflow builds branches on top of each other rather than all off a single base branch — for example, `task-2` branching from `task-1` instead of from `main`. This is useful when work is naturally sequential, such as tasks in a learning curriculum where each stage depends on the previous one's code. The tradeoff is that if an earlier branch in the stack changes (say, review feedback is applied to `task-1`), every branch built on top of it needs to be rebased to incorporate those changes, which can require conflict resolution at each level of the stack.

## Section 4: Commits and Commit Messages

A commit represents an atomic, reviewable unit of change. Good commit messages explain *why* a change was made, not just *what* changed — the diff already shows what changed. A widely used convention is the Conventional Commits format (`feat:`, `fix:`, `refactor:`, `docs:`), which makes it possible to auto-generate changelogs and quickly scan history for the type of each change. Small, focused commits are easier to review, easier to revert individually, and make `git bisect` (binary-searching commit history for a bug) far more effective.

## Section 5: Merging vs Rebasing

Merging combines two branches by creating a new merge commit that has two parents, preserving the exact history of both branches. Rebasing replays commits from one branch onto the tip of another, producing a linear history without merge commits, but it rewrites commit hashes in the process. The general rule is: never rebase a branch that others are actively basing work on unless the team agrees, because rebasing changes commit identities and can silently duplicate or lose work for anyone who already pulled the old commits.

## Section 6: Force-Pushing Safely

After rebasing a branch that has already been pushed to a remote, a normal `git push` will be rejected because the remote history and local history have diverged. `git push --force` overwrites the remote branch unconditionally, which is dangerous if someone else pushed new commits to that branch in the meantime — those commits would be silently discarded. `git push --force-with-lease` is the safer alternative: it only force-pushes if the remote branch is still at the commit your local repo last saw, refusing the push (rather than clobbering it) if someone else's work is already there.

## Section 7: Pull Requests and Code Review

A pull request (PR) is a request to merge one branch into another, typically accompanied by a diff, a description of the change, and a space for reviewers to leave inline comments. PRs serve two functions: catching bugs and design issues before they reach the main branch, and spreading knowledge of the codebase across the team, since reviewers have to read and understand the change. Good PR descriptions explain the motivation for the change, call out any tradeoffs the author considered, and flag anything the author is uncertain about or wants specific feedback on.

## Section 8: Resolving Merge Conflicts

A merge conflict occurs when Git cannot automatically reconcile changes made to the same lines of a file on two different branches. Git marks the conflicting sections with `<<<<<<<`, `=======`, and `>>>>>>>` markers, and the developer must manually choose (or combine) the correct version before completing the merge or rebase. Conflicts are more likely — and harder to resolve — the longer two branches diverge before being merged, which is one of the strongest arguments for merging or rebasing frequently rather than letting a branch sit unintegrated for weeks.

## Section 9: .gitignore and Repository Hygiene

A `.gitignore` file tells Git which files and directories to exclude from version control — typically build artifacts, dependency folders (`node_modules/`, `.venv/`), environment files containing secrets (`.env`), and IDE-specific configuration. Committing files that shouldn't be tracked bloats repository size and, in the case of `.env` files containing API keys, creates a real security risk since removing a secret from history after the fact requires rewriting history entirely (`git filter-repo` or similar), not just deleting the file in a new commit.

## Section 10: Tags and Releases

A Git tag is a fixed pointer to a specific commit, typically used to mark release points (`v1.0.0`, `v1.1.0`). Unlike branches, tags don't move as new commits are added — they're a permanent label for "this is what version 1.0.0 looked like." Semantic versioning (`MAJOR.MINOR.PATCH`) is a common convention for naming tags: increment MAJOR for breaking changes, MINOR for backward-compatible new features, and PATCH for backward-compatible bug fixes, giving downstream consumers a predictable signal about the risk of upgrading.
