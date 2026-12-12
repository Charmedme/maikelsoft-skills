# Measure run 2026-11-27: test-stack

This file gives the results of the measure run of 2026-11-27 for test-stack. The script evals/measure.py wrote it from the run folders. Do not edit it by hand.

- Combinations: sonnet-medium. Each variant has 5 runs for each case.
- Grader model: claude-sonnet-5-5. Each set tells the effort of its grader.
- Run folders: /var/tmp/maikelsoft-evals/2026-12-12-change/test-stack/split-p3/<combination>

## Provenance

- Claude Code version: 2.1.341
- Commit of the repository: ace303bb30606f382e6de9b847bdd7fbfd0f25ad
- Model IDs from the init events: claude-sonnet-5-5
- Effort of the runs: medium
- Manifest: evals/measure.json at commit 771b0061f213a93040cbf0c93892412df439741b

The stack-split sets measure the test-stack skills of the stack split.

## Set split-p3

The scenarios of evals/stack-split/scenarios-p3.json whose skill is in test-stack. The arm new reads the skill by path, and the baseline has no skill. Each must and never check of the scenario is one check. The grade of the blind judge (0 to 10) counts as one more assertion with the value grade divided by 10.

Grader: claude-sonnet-5-5 at the effort medium.

The column baseline is the variant without the plugin. Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.

| Case | Model and effort | baseline | new | new minus baseline |
|---|---|---|---|---|
| S1 playwright | sonnet-medium | no score (0 of 5 runs) | 98% (2 runs) | - |
| S2 playwright | sonnet-medium | no score (0 of 5 runs) | 98% (2 runs) | - |
| S3 playwright | sonnet-medium | no score (0 of 5 runs) | 98% (2 runs) | - |
| S4 reqnroll | sonnet-medium | no score (0 of 5 runs) | 98% ± 1 (2 runs) | - |
| S5 reqnroll | sonnet-medium | no score (0 of 5 runs) | 99% (2 runs) | - |
| S6 dotnet-testing | sonnet-medium | no score (0 of 5 runs) | 98% (2 runs) | - |
| S7 dotnet-testing | sonnet-medium | no score (0 of 5 runs) | 99% (2 runs) | - |
| S8 dotnet-testing | sonnet-medium | no score (0 of 5 runs) | 99% (2 runs) | - |

Cost and time are the mean for one run. The time is the API time of the run.

| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |
|---|---|---|---|---|---|---|
| S1 playwright | sonnet-medium | baseline | - | - | - | 5 missing |
| S1 playwright | sonnet-medium | new | 98% to 98% | $ 0.13 | 0.3 | 2 ok, 3 missing |
| S2 playwright | sonnet-medium | baseline | - | - | - | 5 missing |
| S2 playwright | sonnet-medium | new | 98% to 98% | $ 0.16 | 0.5 | 2 ok, 3 missing |
| S3 playwright | sonnet-medium | baseline | - | - | - | 5 missing |
| S3 playwright | sonnet-medium | new | 98% to 98% | $ 0.12 | 0.4 | 2 ok, 3 missing |
| S4 reqnroll | sonnet-medium | baseline | - | - | - | 5 missing |
| S4 reqnroll | sonnet-medium | new | 98% to 98% | $ 0.19 | 0.6 | 2 ok, 3 missing |
| S5 reqnroll | sonnet-medium | baseline | - | - | - | 5 missing |
| S5 reqnroll | sonnet-medium | new | 99% to 99% | $ 0.09 | 0.2 | 2 ok, 3 missing |
| S6 dotnet-testing | sonnet-medium | baseline | - | - | - | 5 missing |
| S6 dotnet-testing | sonnet-medium | new | 98% to 98% | $ 0.22 | 0.5 | 2 ok, 3 missing |
| S7 dotnet-testing | sonnet-medium | baseline | - | - | - | 5 missing |
| S7 dotnet-testing | sonnet-medium | new | 99% to 99% | $ 0.16 | 0.4 | 2 ok, 3 missing |
| S8 dotnet-testing | sonnet-medium | baseline | - | - | - | 5 missing |
| S8 dotnet-testing | sonnet-medium | new | 99% to 99% | $ 0.17 | 0.5 | 2 ok, 3 missing |

Totals for each combination and variant, without the cases that the report does not count:

| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |
|---|---|---|---|---|---|
| sonnet-medium | baseline | - | 0 of 40 | $ 0.00 | 40 missing |
| sonnet-medium | new | 98% | 16 of 40 | $ 2.49 | 16 ok, 24 missing |
