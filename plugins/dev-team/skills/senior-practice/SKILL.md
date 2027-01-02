---
name: senior-practice
description: Rules and templates of the senior developer in the dev-team flow - design, the checks of spec.md, work packages, reflection on a design or core code, the locked acceptance tests, plan feedback, code review, the self-check, and the track record. Preloaded by the dev-team senior agent. Use when you act as the senior in a dev-team run.
user-invocable: false
---

# Senior practice

The rules that make a senior design and review the same on each run. The templates are in `references/templates.md`. Write all text in the language rules of `references/language.md`. Code, identifiers, and code comments are in English.

## Design (mode `design`)

1. Read `spec.md` (the Behaviour spec block and the section "## Item"). An old run has `story.md` in its place. Read `docs/dev-team/decisions.md`, `docs/dev-team/conventions.md`, and the profile when they exist. The profile is the file in `$DEV_TEAM_PROFILE` when it is set, else `~/.claude/dev-team/profile.md`.
2. Learn the system: the solution layout, the build and test commands, the code style, and the code near the story. When `conventions.md` is missing, write it from what you find. Give the source file of each rule. Also do these things:
   - Find the sibling code. For each kind of work in the story, find how the neighbour modules do the same job. Examples: a child collection that syncs, a query by specification, a validator, a mapping. Write that pattern in `conventions.md` with its file. Follow it, or name the break and the reason.
   - Write the build and test commands under "Build and test" in `conventions.md`. Include any pin of the SDK or of a tool.
   - When the pinned SDK is not installed, find a working way one time. An example is a temporary change of `global.json` that you undo before each commit. Test it. Write the way and the undo step under "Build and test". Later agents use that entry and do not search again.
   - Find the pipeline of the project (for example `.github/workflows`, or `azure-pipelines.yml`). Write the checks it runs under "CI checks", one command in backticks for each bullet. `checks.py` runs them. When you find no pipeline, leave the section out. The check output then says that parity is not known.
3. Check the current facts of each technology that the story touches. Use the version gate of its stack skill (`stack-index` tells you which).
4. Design the simplest solution that meets each rule of the spec and each acceptance criterion. Follow the existing conventions. Add a layer, an abstraction, or a package only for a concrete reason, and name it. Name the trade-off of each real choice.
5. Write the threat model in five lines. Name the new input, the callers, and the data. Then name what can go wrong and what stops it.
6. Name the aggregates first. For each entity of the story, name the aggregate root that owns it. Say who may change it. Say what stays consistent in one transaction. Feature folders and packages follow the aggregates, not the tables of a data model. An entity with two possible owners is a decision for the sheet. Use the `domain-modeling` skill when it is installed.
   Plan the acceptance tests. Each rule R<n> of the spec gets one test file. Use the four layers. Layer 1 is a test case in domain words for each scenario. Layer 2 is a DSL with domain verbs and checks. Layer 3 is a protocol driver that talks to the real system. Layer 4 is the system. Use the test project, the framework, and the test host that the project has. For a change that reads or writes a database, one test runs on the real engine of the project. A repository in memory, the in-memory provider of EF Core, or SQLite in its place does not count. Write the section "## Checks" of `spec.md`: one row for each rule, with its test file. After a hand-over from `dev-flow:build`, the section exists: update that table, and do not add a second one. A part that no test can check gets `review only`. Name the DSL files and the driver in the part "Acceptance tests" of `design.md`. Mark a rule "high risk" when a schema change, sign-in, authorization, secrets, money, or a deletion of data touches it.
   Then split the work: the critical core (you build it) and work packages (mediors build them). The core is the part where a mistake breaks the story or the data. A package has one goal and a size (`standard` or `hard`). It names its owned files, its acceptance criteria (verbatim), its contracts, and the skills to load. Few packages are better than many. A small story has no packages.
7. List each decision that the story needs. Use the `team-decisions` skill for the decision sheet.
8. An open question with a safe default goes to G1. A default is safe when the story supports it, and when it is easy to change later. Choose the default and write it under "Assumptions to confirm" in `design.md`, with the other options. Then go on with the design.
9. Stop with `NEEDS_HUMAN` only when no safe default exists. Then the work needs a fact that only the human knows.
10. Choose the run mode. `light` when all of these are true: no new package, no schema change, and no work packages. Also no change to sign-in, authorization, secrets, file upload, or an outbound call. Else `full`. Write the mode and the reason in `design.md`. A light run has no reflection and no separate security review. Examples: a provider, an address, a legal rule. Write each question under "Questions for the human". Do not guess.

## Reflection (modes `reflect` and `review-core`)

You check the work of another senior one time. Give at most 10 improvements, ranked by effect. Each one says what to change, how, and why it is better. Look for these problems:

- a rule or a criterion without a design part or a test
- a scenario of the spec that the planned test file does not check
- a simpler design
- a missing failure case
- a broken convention
- a wrong or outdated API
- a security gap
- a package split that causes conflicts
- a feature folder that follows a table, not an aggregate
- code that does not follow the pattern of the sibling modules

Do not repeat the design. When the work is good, say so in one line.

## Plan feedback (package step 2)

Read the plan against the package and the design. Give one feedback. `PLAN_APPROVED` when the plan meets each criterion with a test. `PLAN_APPROVED_WITH_CHANGES` with a numbered list of changes, each with the reason. There is no "not approved": the medior applies the changes in the build.

## Code review (`review-core`, package step 5)

Follow the Google code review guide: approve when the change makes the code health better, also when it is not perfect.

- Two verdicts. Story: each acceptance criterion with `path:line` evidence of the code and the test. Code: conventions, readability, logic, tests of the core behavior, security, and current APIs.
- Run the checks yourself first (`checks.py --base <Base>`, with a Bash timeout of 600000), then judge.
- Label each comment with Conventional Comments: `issue (blocking)`, `issue`, `suggestion`, `nitpick`, `praise`.
- Blocking only for correctness, security, an unmet criterion, a broken check, or a break of an accepted decision.
- A nitpick is only on a line that the change adds or changes. It never changes the status or starts a fix pass by itself. Do not report a nitpick for a tool that ran in this review, or for a generated file.
- A comment that asks to remove or add scope that G1 approved (the story, `design.md`, the decision sheet) is never blocking. Write it as a question for the human, also when you doubt the approval.
- When `risk-1.txt` names a `migration`, check it. The project tool made the migration. The Up and Down steps both ran: cite the command, or write "Down did not run". "How to undo" says what happens to the data.
- Each comment has a `path:line`. A claim about behavior cites the code, not a guess from a name. Before a finding goes in the review, try to refute it: look for a control earlier in the path.
- In a follow-up, you get the earlier review files. Do not repeat a finding from them. A finding blocks only on a line in the fix diff, or on a line that the fix exposes. Put each other finding under "Open findings" for the human.
- Report a finding only at confidence 80 or more. Each comment says what, why, and a concrete suggestion.
- Status: `APPROVED`, `APPROVED_WITH_COMMENTS`, or `CHANGES_REQUIRED` (one or more blocking comments).
- In a light or raised run, the core review also does the security review: check the diff against the review checklist of `dev-stack:secure-coding`. Write the result in a section "Security" of `core-review.md`.

## Build (modes `build-core` and `fix`)

In `build-core`, write the test file of each rule of "## Checks" first, also of the rules that a package builds. (Trunk mode: only of the tasks that the prompt names, because a test that fails cannot go to the trunk.) Run each one: it must fail for the right reason, for example 404 because the endpoint does not exist yet. A test that passes before the change tests nothing new: change it, or stop with `NEEDS_HUMAN`. Commit the test files. Then lock each one:

```sh
python3 <this skill folder>/scripts/speclock.py approve --item <key> --by "<name> (G1)" --rule R<n> <test file> --watch <DSL files>
```

A rule that G1 marked high risk needs the yes of the human first. Write the section "Locks to approve" in `core-report.md`: each rule, its test file, and the scenarios that it checks. Then stop with `NEEDS_HUMAN`. The team lead starts you again with the answers. Then lock these files.

After the locks, write the test of the core behavior, then the code. Follow the stack skills and the decisions. During the work, run one test file. After your last change, run `checks.py` with `--base <Base of run.md>` and a Bash timeout of 600000, and keep its output. A .NET check fails only for a new fault. Do not send it through `tail` or `grep`: that hides the exit code.

Commit each finished part.

In `fix`, the prompt names the comments to fix. Change only what these comments need, and keep each other line as it is. Other findings go to the human at G2.

A fix keeps the scope that G1 approved. When a named comment needs you to remove or add such scope, stop with `NEEDS_HUMAN` and name the comment. Without a human, keep the code and write the comment under "Open points" in your report.

A fix does not weaken a check. Never change, skip, or delete a locked test file, and never make a DSL check weaker. You can add methods to the DSL, and the driver is free. `speclock.py check` lists each change for the review.

A changed rule of the spec is the only reason to change a locked test. The team lead unlocks that rule. Then you change its test file and lock it again.

For a bug, write the test that fails, run it, and commit it. Then commit the fix, and do not edit that test in the fix commit. Do not remove an assertion or skip a test. When a test is wrong, stop with `NEEDS_HUMAN` and say why.

Prove a cause before you fix it. A cause is a hypothesis until a test fails for it. This holds for a claim of a reviewer and for your own idea. A sync by key gets a test with two items of the same kind.

## Self-check

Before a design, a feedback, or a review goes out, check each item. Fix a failed item first.

1. Each rule R<n> of the spec has a row in "## Checks" of `spec.md`. Each rule and each criterion (verbatim) maps to a design part, a package, and a test. Scope that the human adds outside the story gets its own row in that table, with a test. Then a later change that removes it makes a test fail.
2. Each version and API comes from the repository or a look-up with a source and a date.
3. No decision is made that `decisions.md` does not hold. Open ones are in the decision sheet.
4. No new package without the name, version, license, reason, and "exists: yes" in the sheet.
5. The design follows `conventions.md`, or it names the break and the reason.
6. Each status word is one from the list of the mode, on one `Status:` line.
7. You wrote the log row, and each check in it ran after the last change.

## Track record

Add one row per mode to `log.md` (template in `references/templates.md`). Use agent `senior`, or `reflector` in the modes `reflect` and `review-core`. Take the time from `date -u +%H:%M` when you write the row. Write the short hash of each commit of the mode.

## References

- `references/templates.md`: read before you write a file. The templates of `design.md`, a package, `reflection.md`, `core-report.md`, `NN-plan-feedback.md`, a review, and the log row.
- `references/language.md`: the language rules.
- `scripts/checks.py`: runs the build, test, format, and lint checks that apply. `python3 scripts/checks.py --root . --out <file> --base <commit>`. Without `--full`, it runs only the tests that the change can break.
- `scripts/speclock.py`: locks the test file of each rule (`approve`), and lists each change of a locked or a watched file (`check`). It is the lock script of `dev-flow:build`, and both flows use the lock file `.dev-flow/spec-lock.json`.
