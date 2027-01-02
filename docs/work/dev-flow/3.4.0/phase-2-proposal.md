# Phase 2: facts and proposal, 2027-01-02

Status: proposal. The owner did not approve a paid run yet.

## Facts

**Fast tests.** One story took 13.5 minutes for $1.56 on this machine. The calls of `checks.py` took approximately 4 minutes of it, and 1 minute of that was the first build. So a faster check alone cannot make such a story 40% faster.

**Slow tests.** The candidate is a private .NET project with 11 test projects and approximately 8000 tests.

- The full suite fits on this machine, with 4 cores and 8 GB of memory, when the test projects run one by one. It took 70 minutes, and at least 2 GB stayed free. Other work also ran on the machine, so the time can be too high.
- An earlier attempt ran all test projects at the same time and used all the memory. That was a fault of the measurement, and also of `checks.py --full`. Now `--full` runs one test project at a time.
- 95 tests failed. The tool `socat` is not on this machine, and the sandbox of the project needs it. That explains the failure of the acceptance tests. It is the probable cause of 92 failures in one other test project. We did not find the cause of the last 2, in the browser tests.
- We replayed the last 300 commits with code through the selection of `checks.py`, without running tests:

| Test projects that the quick check selects | Now | With 2 settings in `delivery.md` |
|--------------------------------------------|-----|----------------------------------|
| 1 to 3 | 25% of the commits | 35% |
| 4 to 10 | 31% | 47% |
| All 11 | 44% | 18% |

- The settings are "Tests for" the folder of the web client, and "No test reads" for the menu file of the manual.
- The largest test project is in 82% of the selections now, and in 75% with the settings. Each project that uses the host is in its tests.

With the measured time of each test project, the quick check compares with the full suite as follows:

| | Now | With 2 settings |
|---|-----|-----------------|
| Average time of the quick check (full: 70 minutes) | 52 minutes | 46 minutes |
| Time saved on average | 25% | 35% |
| Commits with a quick check below 10 minutes | 9% | 10% |

So a selection of whole test projects saves too little time in this project. The proof as planned has a high chance to miss the target of 40%.

## Proposal

1. **First make the selection smaller (no paid runs).** In a large test project, the quick check runs only the test classes that the change can touch. The full run at the end stays. Replay real commits to measure how much time it saves, and how many failures it misses.
2. **Then the proof with fast tests.** Limit: not slower, and the same score. Four stories that we did not use for this version: `dash-lost-update`, `rw-comments`, `rw-account-delete`, and `rw-scheduled-publish`. They have a ticket and hidden tests. With 4 runs for each version: 32 runs, about $50 and 7 hours.
3. **Then the proof with slow tests.** Limit: 40% faster. It can run on this machine, with `socat` and with no other work at the same time. It needs 2 new stories with hidden tests. Estimate the cost after step 1.

Freeze the version after step 1. A later change starts the proof again with other stories.
