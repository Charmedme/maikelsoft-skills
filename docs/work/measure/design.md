# Measure run: design

This file tells how this repository measures its plugins with the least AI use. It also tells how to start a measure run, and what can differ between two dates.

## Decision of 2026-12-05

The owner decided that a full measure run does not happen again. The full run of 2026-11-27 ran each case on Sonnet and Opus, at medium and high effort, 5 times, with and without the plugin. It cost USD 1,960 at API prices, and it used the weekly limit of the account. After the limit, it went on for 3 hours: 908 runs failed with the limit text and still got a `final.md`.

The records of that run show where the cost went:

| Part | Share of the cost |
|---|---|
| Opus (medium and high) | 64 % |
| High effort | 51 % |
| dev-team (a full team build in each run) | 39 % |
| The variant without the plugin | about 50 % of the runs |
| The blind grader | 0.4 % |

The cost comes from the agent runs, not from the grader. Thus the method runs fewer agent runs, and it uses the records again.

## The four layers

### Layer 0: checks without AI, on each change

`python3 evals/measure.py verify <plugin>` runs these checks:

- the unit tests of `tests/`
- the sync check of the shared files
- the manifest check
- `claude plugin validate --strict` for each plugin
- the self test of the dev-stack scorer (`evals/dev-stack/selftest.py`)

The self test applies a good fix and a bad fix to each trap fixture, and it checks that the scorer gives the expected result.

### Layer 1: scoring without AI

`python3 evals/measure.py score all --no-ai` runs only the scorers that use no model. They build the code, run the tests and the probes, and compare the findings with the answer sheets of the planted defects. A score step with `"ai": true` in the manifest and each grade step do not run. Run this step again after a change to a scorer. It costs no tokens.

### Layer 2: a change to a skill

Run the profile `change` with the cases of the changed skill (`--case`). It runs Sonnet at medium effort, 2 times, with the plugin only. The variant without the plugin comes from the records of 2026-11-27. A change to one dev-stack skill is about 4 runs and USD 1.

### Layer 3: a plugin release

Run the profile `release` for the plugin. It runs each case 3 times on Sonnet. It also runs 1 Opus run of at most 6 cases of each set, spread over the case list. All runs are at medium effort. When an Opus case fails and the Sonnet runs pass, run the profile `opus-recheck` for that case. It adds 2 Opus runs.

High effort runs only in the profile `effort-sample`, and only when the records show that high effort changes the result.

## Profiles

The manifest `evals/measure.json` holds the profiles. The top level of the manifest describes the run of 2026-11-27. That run is the cost basis (`cost_basis_root`) and the source of the variants without the plugin.

| Profile | Models and runs | Use |
|---|---|---|
| `change` | Sonnet medium, 2 runs | After a change to a skill, with `--case` |
| `release` | Sonnet medium, 3 runs. Opus medium, 1 run of at most 6 cases of each set | Before a plugin release |
| `opus-recheck` | Opus medium, to 3 runs | A case that failed only on Opus |
| `effort-sample` | Sonnet high, 1 run of 2 cases of each set | Only when the records show an effect of the effort |
| `baseline` | Sonnet medium, 3 runs. Opus medium, 1 run. Only the variant without the plugin | After a model change |

The estimate of `plan` for the profile `release`, from the recorded costs on 2026-12-05:

| Plugin | Runs | USD | Basis |
|---|---|---|---|
| dev-stack | 254 | 65 | records |
| dev-team | 28 | 89 | records |
| dev-setup | 12 | 4 | records |
| product-flow | 35 | 20 | records |
| ux-design | 40 | 29 | records |
| delivery | 94 | 292 | guess |
| review-flow | 48 | 113 | guess |
| dev-docs | 72 | 43 | guess |
| dev-build | 36 | 54 | guess |
| test-stack | 28 | 19 | guess |
| frontend-stack | 4 | 3 | guess |
| security-codefix | 48 | 15 | guess |
| triggers | 1404 | 80 | guess |

A guess is the `cost_guess` of the manifest. These sets have no records, because the limit stopped them on 2026-11-28.

## Safeguards

- **Plan.** `measure.py plan <plugin> --profile <name> --root <folder>` shows each run and its cost before a start.
- **Verify before the pilot.** `measure.py pilot` needs a passed `verify` of the same tree (the commit and the changes in `evals/`, `plugins/`, `shared/`, and `scripts/`).
- **Pilot before the run.** The pilot runs the first case of each set 1 time on the first model of the profile, then scores and grades it. A set passes when each run has a `final.md` and the outcome ok, and the report gives a pass rate. `measure.py run` needs a passed pilot of the same tree for each set.
- **Budget.** `measure.py run` needs `--budget` in USD. At 90 % of the budget, no new runs start. At 100 %, the measure run stops. The pilot has a budget of 2 times its estimate, at least USD 5.
- **Docker.** `verify` first starts a container on the bridge network. During a run, the guard does the same check each 5 minutes and stops the run when it fails. On 2026-11-27, a kernel update without the modules of the running kernel broke Docker. Most runs that needed Docker could not run their tests, but their records looked normal.
- **Usage limit.** When the account hits its usage limit, the runner stops with exit code 75, and `measure.py` stops the measure run. A run with the outcome `infra` or `limit` gets no `final.md`. The next start runs it again.

## Procedure: measure a change to a skill

1. To check the tree, run this command:

   ```sh
   python3 evals/measure.py verify dev-stack --profile change --root /var/tmp/maikelsoft-evals/<date>-change
   ```

2. To see the runs and the cost, run `plan` with the same options and `--case <case> ...`.
3. To check the full chain, run `pilot` with the same options.
4. To start the runs, run `run` with the same options, `--case <case> ...`, and `--budget <USD>`.
5. To write the report, run `report` with the same options.

## The run of 2026-11-27

The run folder `/var/tmp/maikelsoft-evals/measure-2026-11-27` holds the records. It is the cost basis and the source of the variants without the plugin. The 908 records of the limit have `final.not-finished.md`, not `final.md`, so they do not count. The file `not-finished-renames.txt` in that folder lists them.

## Open work

- Select the cases of a change from the git diff. Now the person gives them with `--case`.
- Start the Opus recheck automatically after a release run.
- Read the variant without the plugin from the cost basis in the report.
- Make smaller cases for dev-team, delivery, and review-flow: start from a recorded state and test one step of the flow.
- Get records of the cost of the trigger sets, dev-docs, and dev-build with one pilot each.

## What can differ between two dates

- The claude version. The report shows it.
- The model behind a model ID. The manifest pins the IDs, but the service can change the model behind an ID. After a model change, run the profile `baseline`.
- The commit of the repository. The report shows the commit of each run.
- Outside sources: new NuGet or npm packages and new Docker images. The delivery fixtures have fixed commits.
- The load on the API, and the prices. The cost in `meta.json` uses the prices of that date.

## Limits

- The agent files of dev-team and ux-design set their own effort. The option `--effort` changes only the main session.
- The ux-design scorers give numbers. The adapters of `evals/measure_report.py` turn the numbers into checks.
- A run without a grade counts only its checks. The report shows the number of runs without a grade.
