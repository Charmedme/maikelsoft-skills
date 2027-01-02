# Trunk mode

Use these rules when the section "## Code workflow" of `.claude/rules/delivery.md` says `Flow: trunk`. Without that line, the project uses pull requests: skip this file.

In trunk mode, each task goes to the trunk as soon as it is complete, checked, and reviewed. The item has no pull request. The plan gate stays as it is.

## Split the item into tasks

Write the section "## Tasks" in the plan (`plan.md`, or `design.md` in a team run):

| Task | Behaviour | Rules | Proof | Hidden by |
|------|-----------|-------|-------|-----------|
| T1 | <one behaviour> | R1, R2 | `<test file or command>` | <complete / entry point comes in T3 / setting X is off> |

Each task is SMART:

- **Specific**: one behaviour, and the rules of `spec.md` that it finishes.
- **Measurable**: a test file or a command proves it.
- **Achievable**: about 400 changed lines or fewer, without generated files.
- **Relevant**: it finishes a rule, or a later task needs it.
- **Time-boxed**: it goes to the trunk on the same day. Split a task that does not fit.

The trunk can go live after each task. To hide unfinished work, add the entry point (a route, a button, a registration) in the last task. Use a setting that is off only when that is not possible, and remove the setting in the last task. A migration only adds. Removing an old column or an old contract is a task of its own, after nothing uses it.

A small item with one behaviour is one task. Do not split it more.

## The loop for each task

1. **Start.** Get the newest trunk: `git fetch`, then `git rebase <remote>/<trunk>`. Work on a local branch. Do not push that branch.
2. **Tests.** Write and lock the test files of the rules of this task only. A test of a later task still fails, so it does not go to the trunk.
3. **Build.** Run one test file during the work.
4. **Check.** Commit. Then run the quick check with a Bash timeout of 600000. The command is `checks.py --root . --out <work folder>/checks.md --base <remote>/<trunk>`. Add `--full` when the task touches security, money, or stored data, or when a push deploys.
5. **Review.** A new agent reviews `git diff <remote>/<trunk>...HEAD`. When `riskcheck.py --root . --base <remote>/<trunk> --default-branch <remote>/<trunk>` says `raise: yes`, the security review comes here too. Fix the blocking findings. Commit the fix, and run step 4 again. Then a new agent reads the fix diff only. Each reviewer ends its review file with the line `Land: approved <commit>`. The commit is the `HEAD` that it read. When a blocking finding is open, the line is `Land: refused <commit>`. Ask for this line in the prompt. Do not write or change it yourself.
6. **Land.** Run `land.py reviewed --file <review file>`. Add a second `--file` for the security review. Then run `land.py push`. Add `--full` for a task that touches money or stored data. The files in `docs/work/` can have changes without a commit.

Exit code 3 of `land.py push` means that the trunk moved. Run step 4 again, then `land.py push`. Exit code 1 gives the reason of the refusal: do what it says. Do not use `git push` in its place, and never force a push.

Only the lead session runs `land.py`. An agent that the lead started commits, and does not push.

With more than one agent at the same time, each one works in its own worktree. Land one task at a time.

## CI

Read `Gate` in "## Code workflow":

- `local`: step 4 is the gate. Do not wait for CI.
- `ci`: do not wait for CI either. Look at the last run before the next push. A red run comes first: repair it, or revert the commit.

## Close the item

After the last task:

1. Run `checks.py --fresh --base <the commit before the first task>` in a new worktree of the trunk. Set the Bash timeout to 600000. It runs all tests of the changed solutions. This also finds a file that nobody committed.
2. Do the held-back tests, the mutation check, and the docs step of the flow. A change goes to the trunk as a new task.
3. Commit the work folder, and run `land.py push` one more time. A commit with only work files needs no check and no review.
4. Give the final report. Name the commits on the trunk. Say how to undo them: a new commit that reverts, and the steps for data. The report does not ask for a pull request.

## A mandate of the owner

The owner can give a mandate for one run, for example "choose yourself". Then the plan gate does not wait. Write each choice in the work files as "main session (mandate of <name>, <date>)". Never write it as an answer of the owner. A mandate does not cover a product question, the lock of a high-risk rule, a new package, or a step that nobody can undo.
