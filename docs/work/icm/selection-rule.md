# Selection rule of the prompts (fixed before the screening results)

Date 2026-12-21. I wrote this rule before I looked at a screening result.

1. Variant A runs 3 times on each of the 24 candidates of `evals/icm/cases/candidates.json` (A-only screening, runs in `/var/tmp/maikelsoft-evals/icm/full/screen`).
2. Score of a run: the share of the assertions that pass. The scorer gives the checks and the blind grader gives the judges, as in the full run.
3. I keep a candidate when its mean A score is from 0.3 to 0.9.
4. For each skill, the first 5 kept candidates in the order of `candidates.json` go into the full run.
5. A skill can have fewer than 5 kept candidates. Then the prompt writer gets the A-only results of the candidates of that skill. The prompt writer is a fresh agent that saw no variant B. It writes harder assertions for them, as new cases. These new cases get the same screening. The prompt writer never sees a B result.
6. The screening runs are selection data only. They are not part of the analysis of the full run.
