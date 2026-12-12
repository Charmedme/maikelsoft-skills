# Measure run 2026-11-27: frontend-stack

This file gives the results of the measure run of 2026-11-27 for frontend-stack. The script evals/measure.py wrote it from the run folders. Do not edit it by hand.

- Combinations: sonnet-medium. Each variant has 5 runs for each case.
- Grader model: claude-sonnet-5-5. Each set tells the effort of its grader.
- Run folders: /var/tmp/maikelsoft-evals/2026-12-12-change/frontend-stack/split/<combination>

## Provenance

- Claude Code version: 2.1.341
- Commit of the repository: ace303bb30606f382e6de9b847bdd7fbfd0f25ad
- Model IDs from the init events: claude-sonnet-5-5
- Effort of the runs: medium
- Manifest: evals/measure.json at commit 771b0061f213a93040cbf0c93892412df439741b

The stack-split sets measure the frontend-stack skills of the stack split.

## Set split

The scenarios of evals/stack-split/scenarios.json whose skill is in frontend-stack. The arm new reads the skill by path, and the baseline has no skill. Each must and never check of the scenario is one check. The grade of the blind judge (0 to 10) counts as one more assertion with the value grade divided by 10.

Grader: claude-sonnet-5-5 at the effort medium.

The column baseline is the variant without the plugin. Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.

| Case | Model and effort | baseline | new | new minus baseline |
|---|---|---|---|---|
| S8 webmcp | sonnet-medium | no score (0 of 5 runs) | 99% (2 runs) | - |

Cost and time are the mean for one run. The time is the API time of the run.

| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |
|---|---|---|---|---|---|---|
| S8 webmcp | sonnet-medium | baseline | - | - | - | 5 missing |
| S8 webmcp | sonnet-medium | new | 99% to 99% | $ 0.11 | 0.3 | 2 ok, 3 missing |

Totals for each combination and variant, without the cases that the report does not count:

| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |
|---|---|---|---|---|---|
| sonnet-medium | baseline | - | 0 of 5 | $ 0.00 | 5 missing |
| sonnet-medium | new | 99% | 2 of 5 | $ 0.22 | 2 ok, 3 missing |
