# Speed test of 3.4.0, 2027-01-01

Result: failed. The new version was slower. Do not release it in this form.

## Method

- Stories: `dash-product-code` (medium) and `dash-audit-range` (large) of `evals/delivery`.
- Arm `buildspec`, model Sonnet, 3 runs for each story and version, 12 runs in total.
- Old is `main` at `fcf141e`. New is the work of this branch.
- One run at a time, old and new in turns. Other projects used the same machine, with a load of 7 to 28 on 9 cores.

## Results

| Story | Run | Old minutes | Old cost | Old score | New minutes | New cost | New score |
|-------|-----|-------------|----------|-----------|-------------|----------|-----------|
| product-code | 1 | 9.6 | $1.50 | 11/11 | 16.2 | $1.85 | 11/11 |
| product-code | 2 | 11.9 | $1.37 | 11/11 | 7.3 | $1.26 | 11/11 |
| product-code | 3 | 9.7 | $1.40 | 11/11 | 16.0 | $1.91 | 11/11 |
| audit-range | 1 | 11.1 | $1.84 | 18/18 | 16.7 | $1.47 | 18/18 |
| audit-range | 2 | 10.1 | $1.24 | 18/18 | 15.6 | $1.63 | 14/18 |
| audit-range | 3 | 17.7 | $1.45 | 18/18 | 14.3 | $1.58 | 18/18 |
| Mean | | 11.7 | $1.47 | | 14.4 | $1.62 | |

The mean time is 23% higher. The spread is large, so 23% is not exact.

## Causes

1. No run used `--affected`. The skill text offers it, but each agent ran the full check or no check.
2. `checks.py --root .` failed in 4 runs, because the solution is in `src/Monolith`. The repository has more than one solution.
3. The next call ran the build, all tests, and the format check of the whole solution. The format check took 43 to 81 seconds.
4. The check failed on old faults of the project. These are warnings with `-warnaserror`, 3 test failures, and format faults.
5. Two calls stopped at the 2-minute limit of the Bash tool, and ran again.
6. The full test suite of this project takes approximately 20 seconds. Fewer tests save little time here.

`checks.py` took approximately 2.2 minutes for each new run. The difference between the versions is 2.7 minutes. One new run did not run the checks and took 16.0 minutes, so chance also has an effect.

## The lower score

In run 2 of `audit-range`, 4 hidden tests on time zones failed. `AuditLogTimeZone.StartOfDay` returns a time with a local offset. PostgreSQL probably refuses this, because the other two runs convert to UTC and pass. This cause is not verified. The tests of the run used repositories in memory, so they did not find the fault. We know no direct link with `checks.py`.
