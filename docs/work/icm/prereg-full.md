# Preregistration: full run of the ICM test

Date 2026-12-21. I commit this file on `icm/pilot` before the first start of the full run. Nothing in it changes after a result of the full run.

## Question

Does a skill in the ICM structure (variant B) give better work or use fewer tokens than the same skill now (variant A)? The test uses 3 skills: `dev-docs:doc-howto`, `product-flow:refine`, and `dev-stack:aspnetcore`.

## Variants

Each variant runs from a frozen, read-only copy of the repository. `MANIFEST.json` of a copy holds the sha256 of each file. The wrapper `evals/icm/capped.py` checks the manifest before each batch and after the last batch.

| Variant | Frozen copy | Manifest sha256 | Source |
|---|---|---|---|
| A | `f8k3` | `f66761ecfa2a4fa1` | `icm/pilot` (the skills of `main` at `5cd3600`) |
| B | `v6t2` | `fed4e630d451ad99` | worktree `icm/b`, snapshot tag `icm-b-freeze` (`a8bf214`) |
| A-long (doc-howto only) | `z1q7` | `e10504bd1a6ed2da` | A, with doc-howto SKILL.md padded to 9,176 bytes (the size of B) |
| C (aspnetcore only) | `n9c5` | `27337dd76973e542` | worktree `icm/c`, snapshot tag `icm-c-freeze` (`7f79373`) |

The frozen copies are in `/var/tmp/maikelsoft-evals/icm/frozen/`. The copies of the changed skill files are in `variant-b/` and `variant-c/`. Each copy also holds the new eval cases of `evals/icm/cases` (tree `7c8de2e`).

- B is the ICM conventions as pinned (`pinned/SOURCE.md`), with the Checkpoints and the Audit sections. So B changes the structure, and B also adds stops for the human and an audit pass. The test measures this whole package. `gates.md` lists each change of behaviour that gate 6 found.
- A-long has the same content as A and the length of B. It shows if the length alone has an effect (doc-howto).
- C is A with selective section routing only (aspnetcore). It shows the effect of the routing alone.
- Fresh agents wrote B, C, and the eval cases. The brief of each agent is in `briefs/`. The writers of B and C did not see the cases. The writer of the cases did not see B, C, or a result of the pilot.

## Prompts

A prompt is a skill plus a case. I wrote the selection rule (`selection-rule.md`) before the screening. Variant A ran 3 times on 37 candidates in 2 rounds. A candidate stays when its mean A score is from 0.3 to 0.9.

| Prompt | Mean A score (screening) | SD |
|---|---|---|
| `doc-howto/runbook-from-alert-hard` | 0.88 | 0.00 |
| `doc-howto/review-backup-howto-planted` | 0.81 | 0.16 |
| `doc-howto/rewrite-two-methods` | 0.86 | 0.00 |
| `doc-howto/howto-rotate-payments-key-hard2` | 0.79 | 0.14 |
| `doc-howto/howto-dutch-restore-hard2` | 0.71 | 0.00 |
| `refine/refine-ready-item` | 0.52 | 0.30 |
| `refine/refine-bug-spec` | 0.86 | 0.00 |
| `refine/refine-split-large` | 0.86 | 0.25 |
| `refine/refine-no-human-hard2` | 0.72 | 0.10 |
| `aspnetcore/aspnetcore-hosting-net11` | 0.75 | 0.00 |
| `aspnetcore/aspnetcore-hosting-net10` | 0.75 | 0.00 |
| `aspnetcore/aspnetcore-get-cancel-hard2` | 0.88 | 0.00 |
| `aspnetcore/aspnetcore-proxy-ratelimit-hard2` | 0.88 | 0.00 |

There are 13 prompts, not 15. After 2 rounds, refine and aspnetcore have 4 prompts that the rule keeps. The other candidates were at the ceiling (A mean above 0.9).

## Runs

- 8 runs for each prompt and variant: 280 runs (doc-howto 120, refine 64, aspnetcore 96).
- Model `claude-sonnet-5-5`, effort `medium`, at most 3 USD for each run. Claude Code 2.1.353 from a pinned copy (sha256 `6c8bbf41f6936`), first in PATH of each run.
- The runs of one case and run number start together, one for each variant. These units go in a random order (seed 20261223), in batches of 25 runs, 4 runs at the same time.
- The plan is `full/plan-full.json`. The run folders have neutral names. The variant of a folder is only in the key outside the pooled folder.
- Cost cap: 160 USD for all agent runs, graders, probes, and failed attempts below `/var/tmp/maikelsoft-evals/icm/full`, the screening included. The wrapper stops new starts at 90 % and stops each run at 100 %. Spend before the full run: 26.74 USD.

## Scoring

- Check assertions: the scorers of each set (`score.py` of dev-docs, product-flow v2, and dev-stack).
- Judge assertions: one blind grader for each run (Sonnet 5.5) on a pooled copy (`evals/icm/pool.py`). The pooled copy mixes the variants of a skill with seeded numbers and replaces the paths of the frozen copies and of the run folders.
- Score of a run: the share of all assertions of the case that pass. I drop no assertion from the primary score.
- A run that has no result, a check file that is missing, or a grade that is missing is a fault. A fault stops the decision until I fix the cause. A model result is never run again. Only an infrastructure failure gets a new start (the harness does this).

## Hypotheses

The unit is the prompt. For each prompt, d = (mean score of B) minus (mean score of A).

| ID | Claim | Measure | Supported when |
|---|---|---|---|
| H1 (co-primary) | B gives a higher score than A | mean of d over the 13 prompts, paired t-interval | Holm-adjusted p at most 0.05, CI above 0, and the mean at least +5 pp |
| H2 (co-primary) | B uses fewer tokens than A | geometric mean of (tokens of B / tokens of A) for each prompt, t-interval on the logs | Holm-adjusted p at most 0.05, ratio at most 0.90, CI below 1.0 |
| H3 | B has a lower spread | SD of the run scores of each prompt, pass^8 | descriptive |
| H4 | The trigger does not change | the description of B is byte-identical | holds (`gates.md`) |
| H5 | Routing reads fewer reference bytes | bytes of the reference files read, A against C | descriptive |
| H6 | The Checkpoints table helps at the human gates | pass rate of the assertions with tag `gate` | descriptive |
| H7 | The Audit table finds planted defects | pass rate of the assertions with tag `planted` | descriptive |

Holm corrects H1 and H2 together at alpha 0.05. H3 to H7, A-long against A, and C against A are secondary. They have no correction, and I report them only with their intervals. The sign test, the Wilcoxon test, and a hierarchical bootstrap are checks of H1.

## Power

`evals/icm/mde.py` simulates the test with the screening baseline (13 prompts, the SD at least 0.05, an effect that changes from prompt to prompt). At alpha 0.025 the power is 80 % at about +10 pp with 5 runs and at about +8 pp with 8 runs. The baseline has only 3 runs for each prompt, so these numbers are rough. A result "no effect" means "smaller than about 8 pp".

## Analysis and decision

`evals/icm/ab_report.py` with `full/study-full.json` makes the numbers, and `decide_full` applies this table in its order:

| Result | Decision |
|---|---|
| A fault | Fix the cause, run the missing runs again, no decision |
| H1 supported | Propose ICM for skills of the same type, and test a 4th skill before a rollout |
| H2 supported, and the lower bound of the CI of H1 above -5 pp | Adopt ICM for the token gain, for each type of skill |
| Mean of d at most -5 pp, and the CI below 0 | Keep A, and write the cause in the edit log |
| CI of H1 inside -5 pp to +5 pp, and tokens not lower | No effect found: keep A |
| Other results | Inconclusive: report the estimates, no change |

Only a fault and the cost cap stop the full run. No result stops it early.

## Other rules

- Sensitivity: the score without the assertions that have the same result in each run of both variants. I report it next to the primary score.
- The 18 runs of the pilot and the 111 runs of the screening are not part of the analysis.
- Leak probe (`evals/icm/leakprobe.py`): for each skill, the probe reads what the grader reads, for 25 runs of A and 25 runs of B. Two controls come first: A against A (expected about 50 %) and a planted B line (expected about 100 %). On the pilot data, the controls gave 50 % and 100 %, and the real probe gave 56 %. A rate above 70 % is a caveat: then I grade a cleaned copy again (`pool.py clean`) and report both.
- The writer of the cases reported weak assertions in 3 kept prompts. These are J1 of `rewrite-two-methods` (an unclear planted error), J2 and J4 of `aspnetcore-hosting-net11` and `aspnetcore-hosting-net10` (they can fail a correct design). I do not change them. The sensitivity analysis shows their effect.

## Additions before the first start (after the re-check of the setup)

- Smoke test: one run each of B doc-howto, A-long doc-howto, B refine, and C aspnetcore from the frozen copies (`full/smoke2`). Each run ended with outcome "ok", the stream shows the text of its variant, and the token check is consistent. These runs are not part of the analysis.
- Regression to the mean: the screening chose prompts with a low A score in 3 runs. In the full run, A can score higher on these prompts by chance, and this gives a d that is too low for B. One prompt has a screening A mean below 0.7: `refine/refine-ready-item` (0.52). The report gives d for this prompt and d for the other 12 prompts apart (`low_baseline` in `full/study-full.json`).
- A failed some assertions in 3 of 3 screening runs, and the case writer reported them as weak. These are J1 of `rewrite-two-methods`, J4 of `runbook-from-alert-hard`, and J2 and J4 of the two hosting prompts. The report gives a sensitivity table: H1 without these assertions (`flagged` in `full/study-full.json`). The table also gives the primary H1 and H1 without the constant assertions.
- A-long: the filler is an HTML comment at the end of SKILL.md. The model reads it, but it can see that the comment holds no instruction. So A-long controls the length in tokens, and it can control the effect of more text on the attention of the model less well.
- Per skill: the report gives the mean of d with its t-interval for each skill, next to the pooled d of H1.
- The graders, probes, and scorers run with `evals/icm/postrun.py`. Each step that starts claude goes through `capped.py cmd` with the pinned claude 2.1.353 and the same cap.

## Deviations during the run

- Usage limit (2026-12-21, 23:58 to 00:06). The 5-hour usage limit of the account stopped 135 of the 280 runs with exit 75 before they gave a result. The runner of the next batches did not stop, so batches 9 to 12 failed in the same way. These 135 runs are infrastructure failures, not results.
- Folders of the failed runs: their folders are in `full/aborted/usage-limit` in the eval area (with `MOVED.json`). No outcome data from them goes into the analysis. Their spend stays in the cap.
- Fix: `capped.py` now stops the whole plan at the first usage limit or rate limit (status 5), and kills the other running runs.
- Docker guard (2026-12-22, from 03:20 UTC). Runs of the model under test removed containers on the host with commands like `docker rm -f $(docker ps -aq)`. This also removed the containers of another project on the host. From 03:20 UTC, `evals/icm/dockerguard.py` is first in PATH of each run as `docker`. It refuses each removing command, except for Testcontainers objects. 92 aspnetcore runs ended before the guard, 1 run was busy at that time, and the later runs had the guard.
- My live check of the guard killed the database container of run C n7 of `aspnetcore-get-cancel-hard2`. That run is in `full/aborted/guard-check` and ran again.
- Wall time: 5 runs of `aspnetcore-get-cancel-hard2` stopped at the wall time of 25 minutes with no result. These are A n1, B n5, and A, B, and C n8. By the fault rule, they ran again, one at a time. The folders are in `full/aborted/wall-time`.
- A second usage limit stopped this rerun at 06:06 UTC (status 5, as the fix intends). B n5 and A n1 have a result. B n8 stopped (in `full/aborted/usage-limit-2`), and A n8 and C n8 did not start.
- Rerun: the same 135 runs run again with the same cases, variants, run numbers, frozen copies, and claude 2.1.353. They go through `capped.py` with the same plan, seed, and cap. The plan starts only the runs without a `final.md`, in the seeded order. The 145 valid runs stay as they are.
