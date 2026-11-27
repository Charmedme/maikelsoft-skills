# Measure run: design

This file tells what the measure run measures, how to start it again at a later date, and what can differ between two dates.

## What the run measures

The run measures each plugin of this repository with and without the plugin. It uses the full case list of each eval set.

- Models: `claude-sonnet-5-5` and `claude-opus-5-5`.
- Effort: `medium` and `high`, with the `--effort` option of claude. A combination is one model at one effort, for example `sonnet-high`.
- Runs: 5 runs for each case, variant, and combination.
- Grader: `claude-sonnet-5-5` at the default effort of the model, for each combination.

The manifest `evals/measure.json` holds these values. For each plugin, it holds the eval sets. A set has the runner command, the score and grade commands, the variants, and the case list. One variant of each set has no plugin. The manifest also lists the eval scripts that the run does not use, with the reason.

The pass rate of a run is the share of its assertions that pass. The assertions are the checks of the scorer and the judge assertions of the grader. For each case and combination, the report gives the mean pass rate and the spread over the 5 runs, with and without the plugin. It also gives the cost, the time, and the outcome of each run (ok, stopped, budget, and the infra retries). The provenance comes from `meta.json` of each run: the claude version, the commit, and the model IDs.

## How the run works

Each claude start goes through `evals/harness.py`. The harness isolates the run, checks the init event, starts a run again after an infrastructure failure, and writes `meta.json`.

`evals/measure.py` starts one runner command for each set, combination, case, and variant. Each runner command gets `--parallel 1`. The option `--slots` sets the number of runs at the same time for the full run. The runner skips a run folder that has a `final.md`, so a second start continues the run. When each run of a set and combination has a `final.md`, `measure.py` scores and grades it.

The sets of dev-team, dev-setup, and product-flow have judge assertions and no grader of their own. `evals/measure_grade.py` grades them with a blind copy of each run. The runners of dev-docs, dev-build, and stack-split have their own blind grader (`evals/skillgrade.py` and the judge of `evals/stack-split/run.py`).

The trigger sets have no variant without the plugin. For each query, the report gives the share of the runs that start the expected skill, or that start no wrong skill. A query that expects a skill from outside this repository does not count. The manifest lists each such query with the reason.

The stack-split scenarios test the skills of dev-stack, frontend-stack, and test-stack. The report of each of these plugins has the scenarios of its own skills. The dev-flow set `evals/dev-flow/evals.json` is not in the run, because it tests dev-flow 1.x and 2.x. The review-flow set and the delivery suite measure dev-flow 3.2.0.

## How to start the run again at a later date

1. Copy `evals/measure.json`. Set `date`, `root`, and `report_dir` to the new date. Keep the models, the efforts, and the number of runs.
2. Run `python3 evals/measure.py check`. It compares the case list of each set with the eval files. Add a new case only when you want a new baseline.
3. Run `python3 evals/measure.py run all --dry-run`. Read the number of runs and the cost estimate.
4. Run `python3 evals/measure.py run all --slots 6`. Start the same command again after a stop.
5. Run `python3 evals/measure.py report all`. The reports go to `docs/work/measure/<date>/<plugin>.md`.
6. Compare the reports of the two dates for each case and combination.

On 2026-11-27, a separate driver started the dev-stack runs. The dev-stack set of the manifest has the same commands. To let `measure.py` start the dev-stack set `main`, remove `skip_run` from that set in the manifest.

## What can differ between two dates

- The claude version. The report shows it.
- The model behind a model ID. The manifest pins the IDs, but the service can change the model behind an ID.
- The commit of the repository. The skills, the fixtures, and the scorers can change. The report shows the commit of each run.
- Outside sources. A run can get new NuGet or npm packages and new Docker images. The delivery fixtures have fixed commits.
- The load on the API. More infra retries or stopped runs can change the time and the cost.
- The prices. The cost in `meta.json` uses the prices of that date.
- The time. The time depends on `--slots` and on the other work of the machine.

## Limits

- The agent files of dev-team and ux-design set their own effort. The option `--effort` changes only the main session. dev-team also keeps the model of its agent files. review-flow and delivery copy the plugins with each agent on the model of the combination.
- The ux-design scorers give numbers. The adapters of `evals/measure_report.py` turn the numbers into checks. The manifest gives the metric of each set.
- A run without a grade counts only its checks. The report shows the number of runs without a grade.
- The cost estimate of `--dry-run` is rough. It uses earlier runs when they exist. Otherwise it uses the guess of the manifest.
