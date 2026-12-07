# Measure: the stack plugins installed

The eval set `installed` of dev-stack measures the stack plugins as a user gets them. The runner installs the plugins, and the prompt gives no hint to use a skill. Status: design after one review, 2026-12-07.

## Why

The set `main` gives the skill to the agent: the prompt says "Read `<path>/SKILL.md` and follow it", and the runner blocks the Skill tool. That set measures the text of a skill. It does not measure if Claude loads the skill by itself. The trigger sets measure that, but only for one short query with at most 3 turns and no real work.

The owner wants to know two things for common tasks:

1. Does Claude use a stack skill when the user has installed the plugins?
2. Is the result better than without the plugins?

The owner wants the overall result, not a result for each skill.

## Variants

Both variants use the same prompt and the same tools. Only the installed plugins differ.

| Variant | Plugins | Skill tool |
|---|---|---|
| `bare` | none | on |
| `plugin` | dev-stack and test-stack, with `--plugin-dir` | on |

- The Skill tool is on in both variants. Thus the built-in skills of Claude Code (for example `code-review` and `simplify`) are in both variants, and the comparison stays fair.
- Both variants block the tools Agent, Monitor, Workflow, CronCreate, CronDelete, ScheduleWakeup, and RemoteTrigger. These tools start more agents or later work, and they can make the cost go up.
- Each run has a cap of USD 5 (`--max-budget-usd`).
- The runner copies the 2 plugins to `<root>/dev-stack/_plugins/` and gives these copies to `--plugin-dir`. Thus the run does not learn the path of this repository, which holds the answer files of the evals (`planted/`, `probes/`, `selftest/`).
- The prompt is the common part of `runner.md`, with no skill line. For both variants, the runner replaces one sentence. The old sentence is "Read only the files in the repository and in the skill folder below". The new sentence is "Do not read other repositories on this machine". The new sentence does not name skills, so it does not push the agent to load one.
- `main` keeps its variants `baseline` and `skill` with no change.

### Isolation

The harness keeps the isolation of `main`: `--setting-sources project,local` and `--strict-mcp-config`. A trigger run of 2026-11-27 had the same isolation. Its init event lists only the skills of its plugins and the built-in skills. No personal skill of the machine is in the list.

After each run, the runner checks the init event:

- Each plugin that is not a built-in `cc-plugin-*` plugin must be one of the copies of the variant (`skillrun.foreign_plugins`, which compares the path).
- Each skill name with a plugin part must belong to a plugin of the variant. The variant `bare` has no such skill.

A run that fails the check gets `isolation` with the reason in `meta.json`, and the report leaves it out.

## Measures

For each run:

| Measure | Source |
|---|---|
| Quality | The pass rate of the checks of `evals/dev-stack/score.py` and the judge assertions of `evals/dev-stack/grade.py`, the same as in `main` |
| Skills used | The Skill tool calls in `stream.jsonl`, saved in `meta.json` as `skills_called` |
| Cost and time | `meta.json` |

The rules for the skill measures of a `plugin` run:

- **Stack skill.** A skill of the copies of dev-stack or test-stack. The runner removes the plugin part of the name before it compares. A stub of an old name (for example `dev-stack:dotnet-testing`) is not a stack skill. Built-in skills are not stack skills.
- **Any stack skill used.** The run called at least one stack skill. This is the main measure of use, because many cases match more than one skill.
- **Expected skill used.** The run called the skill of the `skill` field of the case.
- **Skill before the first edit.** The first stack skill call comes before the first Edit, Write, or NotebookEdit call. A review case and a run without an edit get no value.
- **SKILL.md read.** A Read call of a `SKILL.md` in the copies. This is only a second signal.

The headline results, over all runs:

- the share of `plugin` runs that used any stack skill, and the share that used the expected skill,
- the mean pass rate of `plugin` and of `bare`,
- the paired difference for each case (`plugin` minus `bare`), with the count of wins, ties, and losses, and a bootstrap interval of 95 %,
- the same for each kind of case,
- the mean cost of a run of each variant.

The report also shows the split by model and effort, with a warning: each combination has other cases.

`evals/dev-stack/installed.py` reads the run folders and writes `installed.json`. The HTML report uses this file. The skill measures do not go into `checks.json`, so that they do not change the quality pass rate.

### The grader stays blind

`grade.py` copies `final.md` for the grader. In the copy, it replaces each skill name with a plugin part (for example `dev-stack:redis`) with `[skill]`. This also applies to `main`.

## Scenarios

20 cases of `main`, each one time with each variant: 40 runs. Each model and effort gets 5 cases.

| Model and effort | Cases |
|---|---|
| Sonnet medium | csharp-pricing, efcore-shipments, redis-trap, postgresql-trap, secure-coding-review |
| Sonnet high | aspnetcore-get-cancel, dotnet-testing-order-rules, mailkit-confirmation-trap, sqlserver-trap, efcore-review |
| Opus medium | secure-coding-my-orders, rabbitmq-interop-trap, dotnet-observability-trap, aspnetcore-review, wolverine-review |
| Opus high | dotnet-analyzers-strict, elasticsearch-trap, fluentvalidation-trap, csharp-review, dotnet-testing-review |

The kinds:

- 6 common features: csharp-pricing, efcore-shipments, aspnetcore-get-cancel, dotnet-testing-order-rules, secure-coding-my-orders, and dotnet-analyzers-strict.
- 8 features with a known pitfall (the trap cases). A trap is a fact after the training date of the models that the skill holds. Thus a trap case favours the plugin. The report shows the traps apart.
- 6 reviews of a branch with planted mistakes.

The cases cover 13 skills of dev-stack and the skill `dotnet-testing` of test-stack. They do not cover the skills api-design, aspire, aspnetcore-openapi, blazor, dotnet-11, dotnet-mcp, orleans, puppeteersharp, and the Angular skills. The author tuned the skills on these cases, so the gain can be larger than on new tasks. The report says this.

Limits: each case runs one time for each variant. A result for one skill or one model is not reliable. Only the totals are.

## Changes

1. `evals/dev-stack/run.py`: the variants `bare` and `plugin`, the plugin copies, the blocked tools, and the new sentence. After each run, it adds the isolation check and `skills_called`.
2. `evals/dev-stack/installed.py`: the isolation check, the skill measures, and `installed.json` from the run folders.
3. `evals/dev-stack/grade.py`: the skill names in the copy of `final.md`, and a `meta.json` with the cost of the grader. The budget guard of `measure.py` counts only `meta.json` files.
4. `evals/measure-installed.json`: a manifest of its own, with the set `installed` and the profile `installed`. The set has no effect on the manifest `evals/measure.json`. The plan has 4 entries: Sonnet and Opus, medium and high, 1 run each. Each entry names its 5 cases.
5. `evals/measure.py`: the field `cases` of a plan entry. `cases_of` applies it before `max_cases`, so that the pilot gets the first case of the first entry.
6. Unit tests for each change, in `tests/`.

## Run

All commands take `--manifest evals/measure-installed.json --profile installed --root /var/tmp/maikelsoft-evals/2026-12-07-installed`.

1. `measure.py verify dev-stack`.
2. `measure.py plan dev-stack`: the 40 runs and the cost.
3. `measure.py pilot dev-stack`: csharp-pricing on Sonnet medium, both variants.
4. `measure.py run dev-stack --budget 45`. Estimate: about USD 30 to 40 at API prices, with the grader.
5. `measure.py score dev-stack`, then `installed.py`, then the HTML report as an artifact.

## Not in this run

The review proposed a cheaper way to answer the first question. Run each case prompt as a short run with at most 4 turns and no write tools, on all 4 combinations. Such a run costs much less than a full run. It is a good next step when the share of skill use needs more samples.
