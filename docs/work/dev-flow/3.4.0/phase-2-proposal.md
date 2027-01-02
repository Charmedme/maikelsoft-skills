# Phase 2: facts and proposal, 2027-01-02

Status: proposal. The owner did not approve a paid run yet.

## Facts

**Fast tests.** One story took 13.5 minutes for $1.56 on this machine. The calls of `checks.py` took approximately 4 minutes of it, and 1 minute of that was the first build. So a faster check alone cannot make such a story 40% faster.

**Slow tests.** The candidate is a private .NET project with 11 test projects and approximately 4500 tests. Its guide says that the full set takes about an hour.

- The full suite does not fit on this machine. It has 4 cores and 8 GB of memory. The suite ran out of memory after 18 minutes, with 5 of the 11 test projects not ready.
- We replayed the last 300 commits with code through the selection of `checks.py`, without running tests:

| Test projects that the quick check selects | Now | With 2 settings in `delivery.md` |
|--------------------------------------------|-----|----------------------------------|
| 1 to 3 | 25% of the commits | 35% |
| 4 to 10 | 31% | 47% |
| All 11 | 44% | 18% |

- The settings are "Tests for" the folder of the web client, and "No test reads" for the menu file of the manual.
- The largest test project is in 82% of the selections now, and in 75% with the settings. Each project that uses the host is in its tests.

So a selection of whole test projects saves little time in this project. The proof as planned has a high chance to miss the target of 40%.

## Proposal

1. **First make the selection smaller (no paid runs).** In a large test project, the quick check runs only the test classes that the change can touch. The full run at the end stays. Replay real commits to measure how much time it saves, and how many failures it misses.
2. **Then the proof with fast tests.** Limit: not slower, and the same score. Four stories that we did not use for this version: `dash-lost-update`, `rw-comments`, `rw-account-delete`, and `rw-scheduled-publish`. They have a ticket and hidden tests. With 4 runs for each version: 32 runs, about $50 and 7 hours.
3. **Then the proof with slow tests.** Limit: 40% faster. It needs a machine with more memory, and 2 new stories with hidden tests. Estimate the cost after step 1.

Freeze the version after step 1. A later change starts the proof again with other stories.
