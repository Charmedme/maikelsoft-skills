# Preregistration: ICM pilot on doc-howto

Date 2026-12-21. I commit this file before the first eval run of the pilot. It is the plan of section 9 of the ICM test plan, with the facts of this pilot. Nothing in it changes after the first result.

## Question

Does the ICM structure (stage contracts, Checkpoints table, Audit table, selective section routing) make the skill `dev-docs:doc-howto` better, with the same content?

## Variants

| Variant | Branch | Skill folder | SKILL.md sha256 | Size |
|---|---|---|---|---|
| A | `icm/pilot` | `83472466decf4250d33a190a6a6c5888e6183ca0` | `db7a61c4ff382c8dd5c39f92c8028e0895ad01c684312fe283fe301bda72ebcc` | 5,956 bytes, 79 lines |
| B | `icm/b` worktree, not committed (base `5cd3600`) | copy in `variant-b/SKILL.md` | `1dc2f25911c5987ce86badf4f21059cd6c4330bea9071a7b72bcf0c9563b6249` | 9,176 bytes, 120 lines |

- A is the skill of `main` at `5cd3600`. The branch `icm/pilot` adds only the test tools.
- A fresh agent wrote B from the skill files and the pinned ICM files (`pinned/SOURCE.md`, ICM commit `02ba5d85c7871b75c7c702a2d8da6524723d53d4`). The agent did not get the eval cases, the assertions, or this plan.
- The mesh refused the commit of B on `icm/b`, because another session holds the file. So B is frozen by its sha256 and by the copy `variant-b/SKILL.md` on `icm/pilot`. SKILL.md is the only changed file of B. Before each run of B, the sha256 of the worktree file must be equal to the value above. If it is not, the pilot stops.
- B has no `shared/workflow.md` marker lines, so the sync script does not overwrite B. The other skills of dev-docs are the same in A and B.
- B is 54 % larger than A. The pilot does not have a length-matched A.

## Static gates of B (passed before this file)

| Gate | Result |
|---|---|
| 1. `name` and `description` byte-identical | pass (all frontmatter keys are identical) |
| 2. Units: each unit of A is in B | pass: 0 units of A are missing. 42 units only in B, each with a reason in `moves-doc-howto.json` |
| 3. Literals | pass: 28 literals of A are in B. 3 more in B, each with a reason |
| 4. Files | pass: `references/` and `scripts/` are byte-identical, no orphan file |
| skillcheck | 0 errors, 0 warnings |
| doccheck standard | 0 errors, 0 warnings |
| SKILL.md size test | pass |
| `sync_shared.py --check` on `icm/b` | 0 stale |

The blind semantic diff by 2 agents (gate 6 of the plan) is not part of the pilot.

## Runs

- Cases of `evals/dev-docs/evals.json`: `rewrite-english-howto` (id 2), `asks-for-the-format` (id 9), `runbook-from-alert` (id 17).
- 3 runs for each case and variant: 18 runs. Variant `plugin` of the runner (the Skill tool selects the skill).
- Model `claude-sonnet-5-5`, effort `medium`, budget 2 USD for each run. Grader `claude-sonnet-5-5`, effort `medium`.
- The runner of A runs from the worktree of `icm/pilot`, the runner of B from the worktree of `icm/b`. Both runners run at the same time.
- Blind grading: `evals/icm/pool.py` copies the runs of A and B to one root with shuffled numbers, and replaces the worktree paths with one neutral path. One grading pass grades all 18 runs.
- Cost cap: 15 USD for all agent runs, graders, and the leak probe. The runs stop at the cap.

## Hypotheses and metrics

- H1 (primary): the score of B is higher than the score of A. Score of a run = passed assertions / all assertions (checks and judges). Effect: d = the mean over cases of (mean of B minus mean of A), with a hierarchical bootstrap CI.
- H2: B uses fewer tokens. Tokens = input + cache creation + cache read + output, from `evals/icm/tokens.py`. Metric: the median over cases of the ratio B/A.
- H3: B has a lower SD of the run scores in a case.
- Also: cost, turns, time, the skill that each run called, and the leak probe.

With 3 cases and 3 runs, the power is low (about 30 % at +12 pp). The pilot finds only a large loss or a large gain.

## Go/no-go rule (plan section 9, applied in this order)

| Condition | Decision |
|---|---|
| Pipeline fault: a run without `final.md`, an isolation error, tokens missing, or a leak probe above 80 % | Fix, run the pilot again. No decision on ICM |
| d is 10 pp or more below 0, or B fails an assertion that A passes in all 3 runs, in 2 cases | No-go for ICM on this skill |
| d between -3 and +3 pp, and tokens within 10 %, and the cell SD not lower by 20 % | No-go for the full run: no effect found at pilot size |
| A signal and no loss above 3 pp. A signal is: d at least +5 pp, tokens 10 % lower (CI below 1), or the cell SD 20 % lower | Go to stage 2 |
| Each other result | The owner decides: go only with the cheaper part |

`evals/icm/ab_report.py` applies this table. A leak probe above 70 % adds a caveat to H1.
