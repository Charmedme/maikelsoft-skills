# Phase 1: the check command, 2027-01-02

Result: the quick check works on the test project. An agent used it without a reminder. This is one run. It does not prove that the new version is faster: that is phase 2.

## What changed

| No | Point of the handover | Result |
|----|-----------------------|--------|
| 1 | Find the solution | The script takes the solution that holds the changed projects and the projects that use them. It starts `dotnet` in the folder of `global.json`, so the SDK version of the project counts. |
| 2 | Only new failures | `--start` records the warnings and the failed tests during the first build. Without it, the script runs a failed test on the base commit, and the full run builds the base one time. |
| 3 | Format of changed files | The quick run checks only white space. The full run checks all rules. |
| 4 | Affected tests are the default | `checks.py` without options is quick, and it finds the base commit itself. `--full` runs all tests at the end. |
| 5 | The stop at 2 minutes | The skill texts tell the agent to set the timeout of the Bash tool. |
| 6 | Database rule | A change that uses a database needs at least one test on the real engine. |

## Times of the script

Measured on the test project, on a machine with 4 cores. Run `--start` does the first build, which each session needs.

| Run | Seconds |
|-----|---------|
| `--start` | 68 |
| Quick | 48 |
| `--full` | 63 |

These times are from before the review. After the review, the full run compiles more projects. One full run on the result of the story took 101 seconds. It included one build of the base, and a test project that the earlier version left out.

## The run of one story

Story `dash-product-code`, arm `buildspec`, model Sonnet, 1 run, with the version from before the review.

- Hidden tests: 11/11. Time: 13.5 minutes. Cost: $1.56.
- The agent ran `checks.py` 4 times: 1 `--start`, 2 quick runs, and 1 `--full`. Each call had the long timeout, and no call stopped early.
- The command worked the first time. The first quick run failed for a real reason: the encoding of 6 new test files.
- The longest command was the mutation check, with 146 seconds.
- The time is not comparable with `speed-test.md`, because that test ran on another machine.

## What we learned

- The agent sent each call through `tail`, although the skill forbids it. The last line of the output is now the result.
- The format fault came after the lock of the tests, so the agent unlocked 6 files. The skill now tells the agent to check the format before the lock.
- The agent named the solution of the app in each call, so the build of the new acceptance tests was not in the check. The script now also builds a changed project outside that solution.

## Review

Two independent agents read the work, and neither one wrote it.

1. The first one found 5 blocking faults in the check command and 3 gaps in `land.py`. The fix for a conflict in an open log file was correct.
2. The second one checked these fixes. It found 2 blocking faults in rare cases of the full run, and 8 smaller issues.
3. In two more rounds, it found 2 blocking faults for a project reference that the script cannot follow. It tried the last fix itself.

All have a fix. A test covers each fix, except for a path of Windows.

## Decision

After the review, one more change: `--full` runs the test projects one by one, and the time limit counts for each test project. All at the same time, the databases and browsers of a large project used all the memory of a machine with 8 GB. We tried the options on 3 small real test projects, with VSTest and with Microsoft.Testing.Platform. Small and fast test projects take longer this way.

The check only reports a new style warning (a StyleCop or IDE rule), when the project itself only warns about it. The owner chose this on 2027-01-02. On the story, 15 such warnings are in the new test files. Other new warnings still fail the check.
