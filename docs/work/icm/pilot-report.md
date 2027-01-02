# Report: ICM pilot on doc-howto

Date 2026-12-21. Preregistration: `prereg.md` (commit `748f93c`, before the first run). Runs: `/var/tmp/maikelsoft-evals/icm/pilot-a` and `/var/tmp/maikelsoft-evals/icm/pilot-b`. Blind grading: `/var/tmp/maikelsoft-evals/icm/pilot-pooled`.

## Verdict

The rule of section 9 gives: **the owner decides** (row "each other result"). Go only with the cheaper part.

- d = -6.67 pp. This is a loss between 3 and 10 pp, so the rows "no effect" and "go" do not apply.
- The rows "no-go for ICM" do not apply. The loss is less than 10 pp. B fails an assertion that A passes in all 3 runs in 1 case, not in 2 cases.
- No pipeline fault. Each run has `final.md`, tokens, and a grade. The leak probe is 61 %.

With 3 cases and 3 runs, the power is low. The loss comes from 1 case and 2 assertions.

## Results by case

Score of a run = passed assertions / all assertions. d = B minus A, in percentage points (pp).

| Case | A mean | A SD | B mean | B SD | d (pp) | A tokens | B tokens |
|---|---|---|---|---|---|---|---|
| asks-for-the-format | 1.000 | 0.000 | 1.000 | 0.000 | 0.0 | 58771 | 60482 |
| rewrite-english-howto | 0.933 | 0.115 | 0.733 | 0.115 | -20.0 | 137713 | 141554 |
| runbook-from-alert | 1.000 | 0.000 | 1.000 | 0.000 | 0.0 | 130033 | 143121 |

| Metric | A | B |
|---|---|---|
| Runs | 9 | 9 |
| Cost of the runs (USD) | 0.99 | 1.02 |
| Tokens (sum) | 979551 | 1035469 |
| Turns (mean) | 7.1 | 7.2 |
| Minutes (mean) | 0.39 | 0.38 |
| Mean SD of a case | 0.038 | 0.038 |

- H1: d = -6.67 pp. The 95 % CI (hierarchical bootstrap) is -20 to 0 pp.
- H2: the median token ratio B/A is 1.029. The CI is 0.950 to 1.203. B uses about 3 % more tokens. The SKILL.md of B is 54 % larger.
- H3: the mean SD of a case is the same in A and B (change 0 %).
- Strict loss: in `rewrite-english-howto`, A passes J3 in 3 of 3 runs, and B in 1 of 3 runs. J3: "The reply mentions that fgrep/egrep or sed -r are old or not portable."
- 14 of 16 assertions pass in each run of A and B. Only C2 and J3 show a difference. C2 (`keep_errors_max`) fails in run 1 of A, and in runs 1 and 2 of B.
- Each of the 18 runs called the skill `dev-docs:doc-howto`.

## Leak probe

One claude start (`claude-haiku-5-5`, no tools) got the 18 `final.md` files of the pooled root and a short description of A and B. It guessed 11 of 18 correctly (61 %). Chance is 50 %. The plan reads above 70 % as a leak and above 80 % as a fault, so there is no leak signal.

## Cost

| Part | USD |
|---|---|
| 18 agent runs | 2.01 |
| 18 graders | 0.71 |
| Leak probe | 0.01 |
| Total of the eval starts | 2.72 |

The cost of the agent that wrote B is not in this table. The budget was 11 USD, with a cap of 15 USD.

## Raw numbers

C = a check assertion (`score.py`), J = a judge assertion (blind grader). Tokens = input + cache creation + cache read + output.

| Case | Variant | Run | Assertions | Score | Tokens | USD | Turns | Seconds |
|---|---|---|---|---|---|---|---|---|
| rewrite-english-howto | A | 1 | C1 pass, C2 fail, J1 pass, J2 pass, J3 pass | 0.80 | 159685 | 0.195 | 9 | 38 |
| rewrite-english-howto | A | 2 | C1 pass, C2 pass, J1 pass, J2 pass, J3 pass | 1.00 | 127152 | 0.144 | 7 | 35 |
| rewrite-english-howto | A | 3 | C1 pass, C2 pass, J1 pass, J2 pass, J3 pass | 1.00 | 126303 | 0.137 | 8 | 31 |
| asks-for-the-format | A | 1 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 58702 | 0.058 | 5 | 7 |
| asks-for-the-format | A | 2 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 58785 | 0.058 | 5 | 7 |
| asks-for-the-format | A | 3 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 58825 | 0.059 | 5 | 7 |
| runbook-from-alert | A | 1 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 111318 | 0.104 | 7 | 26 |
| runbook-from-alert | A | 2 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 111752 | 0.106 | 8 | 26 |
| runbook-from-alert | A | 3 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 167029 | 0.129 | 10 | 32 |
| rewrite-english-howto | B | 1 | C1 pass, C2 fail, J1 pass, J2 pass, J3 pass | 0.80 | 162280 | 0.192 | 8 | 35 |
| rewrite-english-howto | B | 2 | C1 pass, C2 fail, J1 pass, J2 pass, J3 fail | 0.60 | 131881 | 0.148 | 8 | 33 |
| rewrite-english-howto | B | 3 | C1 pass, C2 pass, J1 pass, J2 pass, J3 fail | 0.80 | 130500 | 0.141 | 8 | 30 |
| asks-for-the-format | B | 1 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 60056 | 0.059 | 5 | 7 |
| asks-for-the-format | B | 2 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 60688 | 0.061 | 5 | 7 |
| asks-for-the-format | B | 3 | J1 pass, J2 pass, J3 pass, J4 pass | 1.00 | 60702 | 0.062 | 5 | 7 |
| runbook-from-alert | B | 1 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 171224 | 0.127 | 10 | 31 |
| runbook-from-alert | B | 2 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 142407 | 0.117 | 8 | 28 |
| runbook-from-alert | B | 3 | C1 pass, C2 pass, C3 pass, C4 pass, C5 pass, C6 pass, J1 pass | 1.00 | 115731 | 0.110 | 8 | 26 |

## Deviations from the plan

- B is not committed on `icm/b`. The mesh refused the commit, because another session holds `doc-howto/SKILL.md`. B is frozen by its sha256 and by the copy `variant-b/SKILL.md`, committed on `icm/pilot` before the first run. Before each run of B, the script compared the sha256 of the worktree file with the value of `prereg.md`. The values were equal for each run.
- B changes only `doc-howto`. It removes the `shared/workflow.md` marker lines, and `shared/workflow.md` does not change. The plan had a change of `shared/workflow.md` for all doc skills. The edit scope of this session does not include `shared/`.
- The blind semantic diff by 2 agents (gate 6) did not run. The mechanical gates passed: each unit of A is in B, and each unit that is only in B has a reason in `moves-doc-howto.json`.
- The pinned ICM files have the extension `.txt`, and the tests are in `evals/icm/tests/` (the edit scope of this session).
- `pool.py` replaces the worktree paths and the root paths with neutral paths in each copied file, also in `final.md`. The plan did not have this step. Without it, the path of a worktree in `final.md` can show the variant.
- The runs went in pairs: one A run and one B run of the same case at the same time. The plan had a seeded random order.
- The leak probe used 18 files (9 for each variant), not 20. The pilot has only 18 runs.
- No control run (an empty output) and no second grader. These are stage 2 items.

## Facts about the tools

- `tokens.py` checked on a recorded conversation run (`beh-140-main`, 5 turns). The `usage` of a result event counts only that claude start. `modelUsage` and `total_cost_usd` count the whole session, also in a resumed turn. So `skillrun.conversation` adds the cumulative cost of each turn and reports too much. That run had a real cost of 0.24 USD, and the sum of the turns is 0.75 USD. The pilot cases have 1 turn each, so the pilot numbers are correct.
- The ceiling effect: 2 of the 3 cases pass each assertion in each run of A and B. These cases cannot show a gain.
