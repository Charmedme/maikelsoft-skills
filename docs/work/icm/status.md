# ICM test: status when the test stopped

Status: stopped by the owner on 2026-12-22, before the end. The test is not complete. The numbers below are interim numbers. Do not use them as a final result.

## What the test compared

The test compared the current skill text (variant A) with an ICM rewrite (variant B) on 13 prompts for 3 skills: doc-howto, refine, and aspnetcore. Variant A-long is variant A with filler text to the length of variant B. Variant C is aspnetcore with section routing only. The preregistration is in `prereg-full.md`.

## State of the runs

- 278 of 280 runs have a result.
- The n8 unit of `aspnetcore-get-cancel-hard2` is not complete: the variants A, B, and C must run again.
- The analysis still counts 5 old wall-time runs as faults, so its decision is FAULT.
- Spend: USD 100.18 of the USD 160 cap.

## Interim results

| Measure | Result |
|---|---|
| H1, pass rate B minus A | +1.2 pp, CI [-0.3, +2.6], p 0.11 |
| H2, tokens B divided by A | 1.05, CI [1.00, 1.11] |
| B minus A for each skill | aspnetcore +0.4 pp, doc-howto +0.4 pp, refine +2.9 pp |
| A-long minus A | +1.7 pp |
| Leak probe, real (doc-howto, refine, aspnetcore) | 40 %, 52 %, 60 % |
| Leak probe, controls | 42 %, 38 %, 47 % |

The interim results show no clear effect of ICM on the pass rate. Variant B used approximately 5 % more tokens than variant A, not fewer.

## Problems during the run

- The account usage limit stopped the runs 2 times. The 135 runs of the first stop ran again. `capped.py` now stops the whole plan when the limit occurs.
- Models under test ran `docker rm -f $(docker ps -aq)` and `pkill -f testhost` on the host. These commands also stopped containers and test processes of another project. A docker guard (`evals/icm/dockerguard.py`) now refuses each removing docker command, except for objects with the Testcontainers label. The guard does not block `pkill`.
- 5 aspnetcore runs stopped at the wall time, because of high CPU load and containers that other runs removed.

## Where the data is

- Run data: `/var/tmp/maikelsoft-evals/icm/full/`
- Deviations: `prereg-full.md`
- Rerun plan for the 3 missing runs: `full/plan-rerun-serial.json`

## Lesson for later eval runs

Eval runs that let a model run shell commands need isolation from the host. Run them in a container or a VM, or block commands that change other processes and containers.
