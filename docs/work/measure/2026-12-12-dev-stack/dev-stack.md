# Measure run 2026-11-27: dev-stack

This file gives the results of the measure run of 2026-11-27 for dev-stack. The script evals/measure.py wrote it from the run folders. Do not edit it by hand.

- Combinations: sonnet-medium. Each variant has 5 runs for each case.
- Grader model: claude-sonnet-5-5. Each set tells the effort of its grader.
- Run folders: /var/tmp/maikelsoft-evals/2026-12-12-dev-stack/dev-stack/<combination>, /var/tmp/maikelsoft-evals/2026-12-12-dev-stack/dev-stack/split-api/<combination>, /var/tmp/maikelsoft-evals/2026-12-12-dev-stack/dev-stack/split/<combination>

## Provenance

- Claude Code version: 2.1.341
- Commit of the repository: b86749799c2acc986108ed24a7b6070094bb978a
- Model IDs from the init events: claude-sonnet-5-5
- Effort of the runs: medium
- Manifest: evals/measure.json at commit b86749799c2acc986108ed24a7b6070094bb978a

measure.py starts the dev-stack set main like the other sets. On 2026-11-27, a separate driver did the first start. measure.py skips the runs of that start that have a final.md. The stack-split sets measure the new dev-stack skills of the stack split.

## Set main

Each run counts the check assertions of evals/dev-stack/score.py (checks.json) and the judge assertions of the blind grader (grade.json).

Grader: claude-sonnet-5-5 at the default effort of the model.

The column baseline is the variant without the plugin. Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.

| Case | Model and effort | baseline | skill | skill minus baseline |
|---|---|---|---|---|
| csharp-pricing | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| csharp-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-get-cancel | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| efcore-shipments | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| efcore-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-testing-order-rules | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-testing-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-analyzers-strict | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-analyzers-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-my-orders | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| csharp-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| efcore-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-testing-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-analyzers-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| postgresql-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| postgresql-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| sqlserver-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| sqlserver-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| redis-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| redis-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| elasticsearch-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| elasticsearch-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| rabbitmq-interop-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| rabbitmq-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| wolverine-outbox-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| wolverine-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| mailkit-confirmation-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| mailkit-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-openapi-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-openapi-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| fluentvalidation-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| fluentvalidation-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-observability-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-observability-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| puppeteersharp-trap | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| puppeteersharp-review | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| angular-delete | sonnet-medium | no score (0 of 5 runs) | 100% (2 runs) | - |
| angular-edit-hard | sonnet-medium | no score (0 of 5 runs) | 100% (2 runs) | - |
| angular-review-hard | sonnet-medium | no score (0 of 5 runs) | 100% (2 runs) | - |
| api-design-review-juice | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-openapi-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| aspnetcore-openapi-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-observability-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| dotnet-observability-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| elasticsearch-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| elasticsearch-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| fluentvalidation-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| fluentvalidation-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| mailkit-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| mailkit-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| postgresql-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| postgresql-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| puppeteersharp-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| puppeteersharp-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| rabbitmq-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| rabbitmq-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| redis-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| redis-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-hard-access | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-hard-auth | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-hard-injection | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-hard-platform | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| secure-coding-review-nuget | sonnet-medium | no score (0 of 5 runs) | 100% (2 runs) | - |
| sqlserver-hard | sonnet-medium | no score (0 of 5 runs) | 97% ± 4 (2 runs) | - |
| sqlserver-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| web-security-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| web-security-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| wolverine-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| wolverine-review-hard | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |

Cost and time are the mean for one run. The time is the API time of the run.

| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |
|---|---|---|---|---|---|---|
| csharp-pricing | sonnet-medium | baseline | - | - | - | 5 missing |
| csharp-pricing | sonnet-medium | skill | - | - | - | 5 missing |
| csharp-review | sonnet-medium | baseline | - | - | - | 5 missing |
| csharp-review | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-get-cancel | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-get-cancel | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-review | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-review | sonnet-medium | skill | - | - | - | 5 missing |
| efcore-shipments | sonnet-medium | baseline | - | - | - | 5 missing |
| efcore-shipments | sonnet-medium | skill | - | - | - | 5 missing |
| efcore-review | sonnet-medium | baseline | - | - | - | 5 missing |
| efcore-review | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-testing-order-rules | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-testing-order-rules | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-testing-review | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-testing-review | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-analyzers-strict | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-analyzers-strict | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-analyzers-review | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-analyzers-review | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-my-orders | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-my-orders | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-review | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-review | sonnet-medium | skill | - | - | - | 5 missing |
| csharp-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| csharp-trap | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-trap | sonnet-medium | skill | - | - | - | 5 missing |
| efcore-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| efcore-trap | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-testing-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-testing-trap | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-analyzers-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-analyzers-trap | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-trap | sonnet-medium | skill | - | - | - | 5 missing |
| postgresql-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| postgresql-trap | sonnet-medium | skill | - | - | - | 5 missing |
| postgresql-review | sonnet-medium | baseline | - | - | - | 5 missing |
| postgresql-review | sonnet-medium | skill | - | - | - | 5 missing |
| sqlserver-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| sqlserver-trap | sonnet-medium | skill | - | - | - | 5 missing |
| sqlserver-review | sonnet-medium | baseline | - | - | - | 5 missing |
| sqlserver-review | sonnet-medium | skill | - | - | - | 5 missing |
| redis-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| redis-trap | sonnet-medium | skill | - | - | - | 5 missing |
| redis-review | sonnet-medium | baseline | - | - | - | 5 missing |
| redis-review | sonnet-medium | skill | - | - | - | 5 missing |
| elasticsearch-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| elasticsearch-trap | sonnet-medium | skill | - | - | - | 5 missing |
| elasticsearch-review | sonnet-medium | baseline | - | - | - | 5 missing |
| elasticsearch-review | sonnet-medium | skill | - | - | - | 5 missing |
| rabbitmq-interop-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| rabbitmq-interop-trap | sonnet-medium | skill | - | - | - | 5 missing |
| rabbitmq-review | sonnet-medium | baseline | - | - | - | 5 missing |
| rabbitmq-review | sonnet-medium | skill | - | - | - | 5 missing |
| wolverine-outbox-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| wolverine-outbox-trap | sonnet-medium | skill | - | - | - | 5 missing |
| wolverine-review | sonnet-medium | baseline | - | - | - | 5 missing |
| wolverine-review | sonnet-medium | skill | - | - | - | 5 missing |
| mailkit-confirmation-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| mailkit-confirmation-trap | sonnet-medium | skill | - | - | - | 5 missing |
| mailkit-review | sonnet-medium | baseline | - | - | - | 5 missing |
| mailkit-review | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-openapi-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-openapi-trap | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-openapi-review | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-openapi-review | sonnet-medium | skill | - | - | - | 5 missing |
| fluentvalidation-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| fluentvalidation-trap | sonnet-medium | skill | - | - | - | 5 missing |
| fluentvalidation-review | sonnet-medium | baseline | - | - | - | 5 missing |
| fluentvalidation-review | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-observability-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-observability-trap | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-observability-review | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-observability-review | sonnet-medium | skill | - | - | - | 5 missing |
| puppeteersharp-trap | sonnet-medium | baseline | - | - | - | 5 missing |
| puppeteersharp-trap | sonnet-medium | skill | - | - | - | 5 missing |
| puppeteersharp-review | sonnet-medium | baseline | - | - | - | 5 missing |
| puppeteersharp-review | sonnet-medium | skill | - | - | - | 5 missing |
| angular-delete | sonnet-medium | baseline | - | - | - | 5 missing |
| angular-delete | sonnet-medium | skill | 100% to 100% | $ 0.27 | 1.3 | 2 ok, 3 missing |
| angular-edit-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| angular-edit-hard | sonnet-medium | skill | 100% to 100% | $ 0.34 | 1.7 | 2 ok, 3 missing |
| angular-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| angular-review-hard | sonnet-medium | skill | 100% to 100% | $ 0.19 | 0.9 | 2 ok, 3 missing |
| api-design-review-juice | sonnet-medium | baseline | - | - | - | 5 missing |
| api-design-review-juice | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-openapi-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-openapi-hard | sonnet-medium | skill | - | - | - | 5 missing |
| aspnetcore-openapi-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| aspnetcore-openapi-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-observability-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-observability-hard | sonnet-medium | skill | - | - | - | 5 missing |
| dotnet-observability-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| dotnet-observability-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| elasticsearch-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| elasticsearch-hard | sonnet-medium | skill | - | - | - | 5 missing |
| elasticsearch-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| elasticsearch-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| fluentvalidation-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| fluentvalidation-hard | sonnet-medium | skill | - | - | - | 5 missing |
| fluentvalidation-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| fluentvalidation-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| mailkit-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| mailkit-hard | sonnet-medium | skill | - | - | - | 5 missing |
| mailkit-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| mailkit-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| postgresql-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| postgresql-hard | sonnet-medium | skill | - | - | - | 5 missing |
| postgresql-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| postgresql-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| puppeteersharp-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| puppeteersharp-hard | sonnet-medium | skill | - | - | - | 5 missing |
| puppeteersharp-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| puppeteersharp-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| rabbitmq-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| rabbitmq-hard | sonnet-medium | skill | - | - | - | 5 missing |
| rabbitmq-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| rabbitmq-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| redis-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| redis-hard | sonnet-medium | skill | - | - | - | 5 missing |
| redis-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| redis-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-hard-access | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-hard-access | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-hard-auth | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-hard-auth | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-hard-injection | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-hard-injection | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-hard-platform | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-hard-platform | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| secure-coding-review-nuget | sonnet-medium | baseline | - | - | - | 5 missing |
| secure-coding-review-nuget | sonnet-medium | skill | 100% to 100% | $ 0.15 | 0.6 | 2 ok, 3 missing |
| sqlserver-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| sqlserver-hard | sonnet-medium | skill | 94% to 100% | $ 0.65 | 4.1 | 2 ok, 3 missing |
| sqlserver-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| sqlserver-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| web-security-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| web-security-hard | sonnet-medium | skill | - | - | - | 5 missing |
| web-security-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| web-security-review-hard | sonnet-medium | skill | - | - | - | 5 missing |
| wolverine-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| wolverine-hard | sonnet-medium | skill | - | - | - | 5 missing |
| wolverine-review-hard | sonnet-medium | baseline | - | - | - | 5 missing |
| wolverine-review-hard | sonnet-medium | skill | - | - | - | 5 missing |

Totals for each combination and variant, without the cases that the report does not count:

| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |
|---|---|---|---|---|---|
| sonnet-medium | baseline | - | 0 of 370 | $ 0.00 | 370 missing |
| sonnet-medium | skill | 99% | 10 of 370 | $ 3.20 | 10 ok, 360 missing |

## Set split

The scenarios of evals/stack-split/scenarios.json whose skill is in dev-stack. The arm new reads the skill by path, and the baseline has no skill. Each must and never check of the scenario is one check. The grade of the blind judge (0 to 10) counts as one more assertion with the value grade divided by 10.

Grader: claude-sonnet-5-5 at the effort medium.

The column baseline is the variant without the plugin. Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.

| Case | Model and effort | baseline | new | new minus baseline |
|---|---|---|---|---|
| S1 dotnet-11 | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S2 orleans | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S3 aspire | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S4 blazor | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S5 blazor | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S6 dotnet-mcp | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |
| S7 api-design | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |

Cost and time are the mean for one run. The time is the API time of the run.

| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |
|---|---|---|---|---|---|---|
| S1 dotnet-11 | sonnet-medium | baseline | - | - | - | 5 missing |
| S1 dotnet-11 | sonnet-medium | new | - | - | - | 5 missing |
| S2 orleans | sonnet-medium | baseline | - | - | - | 5 missing |
| S2 orleans | sonnet-medium | new | - | - | - | 5 missing |
| S3 aspire | sonnet-medium | baseline | - | - | - | 5 missing |
| S3 aspire | sonnet-medium | new | - | - | - | 5 missing |
| S4 blazor | sonnet-medium | baseline | - | - | - | 5 missing |
| S4 blazor | sonnet-medium | new | - | - | - | 5 missing |
| S5 blazor | sonnet-medium | baseline | - | - | - | 5 missing |
| S5 blazor | sonnet-medium | new | - | - | - | 5 missing |
| S6 dotnet-mcp | sonnet-medium | baseline | - | - | - | 5 missing |
| S6 dotnet-mcp | sonnet-medium | new | - | - | - | 5 missing |
| S7 api-design | sonnet-medium | baseline | - | - | - | 5 missing |
| S7 api-design | sonnet-medium | new | - | - | - | 5 missing |

Totals for each combination and variant, without the cases that the report does not count:

| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |
|---|---|---|---|---|---|
| sonnet-medium | baseline | - | 0 of 35 | $ 0.00 | 35 missing |
| sonnet-medium | new | - | 0 of 35 | $ 0.00 | 35 missing |

## Set split-api

The scenarios of evals/stack-split/scenarios-api.json whose skill is in dev-stack. The arm new reads the skill by path, and the baseline has no skill. Each must and never check of the scenario is one check. The grade of the blind judge (0 to 10) counts as one more assertion with the value grade divided by 10.

Grader: claude-sonnet-5-5 at the effort medium.

The column baseline is the variant without the plugin. Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.

| Case | Model and effort | baseline | new | new minus baseline |
|---|---|---|---|---|
| S9 api-design | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |

Cost and time are the mean for one run. The time is the API time of the run.

| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |
|---|---|---|---|---|---|---|
| S9 api-design | sonnet-medium | baseline | - | - | - | 5 missing |
| S9 api-design | sonnet-medium | new | - | - | - | 5 missing |

Totals for each combination and variant, without the cases that the report does not count:

| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |
|---|---|---|---|---|---|
| sonnet-medium | baseline | - | 0 of 5 | $ 0.00 | 5 missing |
| sonnet-medium | new | - | 0 of 5 | $ 0.00 | 5 missing |
