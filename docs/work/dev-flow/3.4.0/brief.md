# Brief: one check command and trunk mode

Status: approved (G1, 2026-12-28)

## Need

In a team run on a large .NET project of the owner on 2026-12-28, agents waited for scripts during about 80% of their active time. Builds and tests were about 73% of the script time. In a log of four hours, 265 test runs took 414 minutes. About 40% of that time was the same command again in the same worktree. The log cuts long commands, so the real share can be lower.

`dev-team` and `dev-flow` keep all work on a branch until the end. The owner works on the trunk. Research: `docs/work/dev-team/trunk-based-research.md`.

## Part 1: the check command

`checks.py` moves from `plugins/dev-team/shared/` to `shared/`, so that solo and team use one script. It gets these options:

1. `--affected --base <ref>`: run only the test projects that the change can break. For .NET, follow the project references from the changed files. A change outside a known project (for example `Directory.Build.props`) runs all tests.
2. A pass counts again when no file changed since that pass. The script compares the content of the files and the command. A failure never counts again. `--fresh` runs all checks.
3. The locked tests check is one of the checks.
4. The exit code is the real result. The skill tells the agent not to send the output through `tail` or another command.
5. The report gives the seconds of each check. A project can name a command that goes before each check, for example a queue script.

Goes wrong when: the script skips a test that the change breaks. The full suite at the end of the story finds this.

## Part 2: trunk mode

1. **Split.** The plan has SMART tasks. Each task names its behaviour, its rules, its test, and how unfinished work stays hidden. The trunk can go live after each task.
2. **Build.** Write and lock the tests of this task only. During the build, run one test file.
3. **Check.** Run the check command with `--affected`.
4. **Review.** A new agent reviews the diff of the task. A risk of `riskcheck.py` adds the security review. One fix pass.
5. **Land.** Rebase. When the trunk moved, run the check command again. The lead session pushes. An agent that the lead started never pushes.
6. **Close.** After the last task, run the full suite in a new worktree. Then do the held-back tests, the mutation check, the docs, and the report.

Goes wrong when: tests of a later task reach the trunk and fail, or a push deploys by itself without the full checks.

## Settings

`/setup` writes a section `## Code workflow` in `.claude/rules/delivery.md`:

| Setting | Values | Default |
|---------|--------|---------|
| Flow | `trunk`, `pull request` | `pull request`, as today |
| Gate | `local`, `ci` | `local` for trunk, `ci` for pull request |
| Push deploys | `yes`, `no` | The value that `/setup` finds, else a question |

The work process (Kanban first) is a different setting and a different brief. Release Flow and Git flow come later.

## Success criteria

- The stories of the delivery suite take at least 40% less time than today, with the same score on the hidden tests.
- Each push has a passed check and a passed review of the same content.
- A project without the new section works as before.

## Limits

- No force push. No push when a check fails or a blocking finding is open.
- The Autonomous process does not use trunk mode, because its `main` holds only work with a Go.

## Decisions

| No | Decision | Who |
|----|----------|-----|
| T1 | The lead session can push straight to `main` in trunk mode, after the local tests and the independent review. Not in Autonomous. | human, 2026-12-28 |
| T2 | The review comes before the push. | human, 2026-12-28 |
| T3 | Kanban is the first work process. | human, 2026-12-28 |
| T4 | Affected tests before each push, and the full suite one time at the end of the story. Security, money, and data changes get the full suite before each push. | recommended |
| T5 | The local gate is the default of trunk mode. CI on each push is an option. | recommended |
| T6 | The plan gate stays. A mandate of the owner for one run can replace it. The lead records its own choices as its own. | recommended |
| T7 | Versions: `dev-flow` 3.4.0, `dev-team` 1.3.0, `dev-setup` 1.2.0. | recommended |

## Tests

- Unit tests for `checks.py`: it has none today. Include a change in a shared project, a deleted file, a new file, and a failure after a pass.
- The delivery suite, 3 runs before and 3 runs after, for solo and for team.
- A test repository with two tasks where the trunk moves between the check and the push.
