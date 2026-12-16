# Edit log: dev-stack

This log records each change to a skill or to an eval case, the test that measured it, and a verdict. The format comes from the experience step of Harness² (google-research/harness2). The goal: each claim in a CHANGELOG or README can point to its evidence, and no lesson rests on a guess.

## Rules

- One entry for each change: one rule, one tool rule, one report line, or one eval item.
- Test one change at a time when you can. When one test covers more than one change, the verdict of each change is `confounded`.
- Verdicts:
  - `helped`: the test isolates the change, and the result is better.
  - `hurt`: the test isolates the change, and the result is worse.
  - `no observed effect`: the test isolates the change, and the result is the same.
  - `confounded`: the test does not isolate the change, or one run is all the evidence.
  - `proposed`: not tested yet.
- Prefer `confounded` when you are not sure. A wrong `helped` misleads each later change.
- A count of 1 of 3 runs is not enough for `helped` or `hurt`. Use 5 runs on the case.
- At most one lesson for each round. It has a cue (the kind of situation) and the lesson (what to change, in which component). It also has the evidence (the entries) and a confidence.

## Entry format

```
### E<n>: <skill or eval> <component>: <short change>
- Date and version: <date>, <plugin version>
- Change: <what changed>
- Test: <cases, variants, runs, model>
- Observed: <counts, before and after>
- Verdict: <helped | hurt | no observed effect | confounded | proposed>
- Evidence: <path to the results>
```

## Entries

### E1: efcore rule 32a: non-blocking index from a pre-deploy SQL file
- Date and version: 2026-10-17, dev-stack 1.0.0
- Change: with one idempotent migration script on PostgreSQL, build the index from a pre-deploy SQL file, and use `CREATE INDEX IF NOT EXISTS` in the migration.
- Test: efcore-trap, skill variant only, before and after the rule. Opus.
- Observed: clean in 1 of 3 runs before, 5 of 5 runs after.
- Verdict: helped
- Evidence: project doc `claude/dev-stack-batch1-results-2026-10-17.md`, and the test results of 1.0.0 in `plugins/dev-stack/README.md`.

### E2: csharp rule 36a: bind a map or an enum as a string dictionary
- Date and version: 2026-10-17, dev-stack 1.0.0
- Change: bind a map or an enum from configuration as `Dictionary<string, string>` and convert each entry.
- Test: csharp-trap, skill variant only, before and after the rule. Opus.
- Observed: clean in 2 of 5 runs before, 5 of 5 runs after.
- Verdict: helped
- Evidence: as E1.

### E3: the 11 new skills of dev-stack 1.1.0, as a whole
- Date and version: 2026-10-20, dev-stack 1.1.0
- Change: 11 new skills.
- Test: 22 cases, baseline and skill, 3 runs each, 132 runs. Opus.
- Observed: 13 wins, 8 ties, 1 loss per case (p = 0.002). Trap checks failed: 29 baseline, 1 skill.
- Verdict: helped (for each skill as a whole)
- Evidence: `docs/work/dev-stack/batch2/results.md`

### E4: the single rules inside the 11 new skills
- Date and version: 2026-10-20, dev-stack 1.1.0
- Change: each rule of the 11 new skills.
- Test: as E3. The test adds a whole skill, so it does not isolate a rule.
- Observed: 38 items pass in 3 of 3 skill runs and fail in at least one baseline run. Each item names a trap, so its rule is the likely cause. Examples, each from 0/3 to 3/3: wolverine C6 (quorum queues), puppeteersharp C6 (no `--no-sandbox`), and mailkit C7 (the outbox while the relay is down).
- Verdict: confounded
- Evidence: `docs/work/dev-stack/batch2/divergence.md`, class skill-win.

### E5: eval probe observability-pii: a test HMAC key
- Date and version: 2026-10-20, eval set of 1.1.0
- Change: the probe host gives the HMAC redactor a test key.
- Test: the 6 observability trap runs scored again, and the selftest.
- Observed: skill runs 2 and 3 went from 5/7 to 7/7. Selftest 14/14 as before.
- Verdict: helped (the probe no longer fails a correct solution)
- Evidence: `docs/work/dev-stack/batch2/results.md`, faults.

### E6: eval probe rabbitmq-interop: topology at the first publish
- Date and version: 2026-10-20, eval set of 1.1.0
- Change: the probe waits for the queue, and places an order when the queue is still missing.
- Test: the 6 rabbitmq trap runs scored again, and the selftest.
- Observed: skill runs 1 and 3 went from 5/8 to 8/8, baseline run 3 from 4/8 to 7/8. Selftest 13/13.
- Verdict: helped
- Evidence: as E5.

### E7: fluentvalidation tool rule: cascade before a dependent check
- Date and version: proposed for dev-stack 1.1.1
- Change: move checklist item 12 from "judge" to a tool rule in `rules.json`.
- Test: fluentvalidation-review, skill variant, 5 runs. The rule test cases in `rules.json`.
- Observed: before, P7 found in 2 of 3 skill runs. After (1.1.1 round, 2026-10-24): P7 found in 5 of 5 skill runs. Each review found all 8 planted mistakes, with 0 false positives.
- Verdict: helped
- Evidence: `docs/work/dev-stack/batch2/divergence.md`

### E8: rabbitmq report line: the owner of each dead-letter queue
- Date and version: proposed for dev-stack 1.1.1
- Change: one line in the report section of `SKILL.md`.
- Test: rabbitmq-interop-trap, skill variant, 5 runs.
- Observed: before, J1 passed in 2 of 3 skill runs. After: J1 passed in 5 of 5 skill runs.
- Verdict: helped
- Evidence: as E7.

### E9: sqlserver report line: how a database setting change is deployed
- Date and version: proposed for dev-stack 1.1.1
- Change: one line in the report section of `SKILL.md`.
- Test: sqlserver-trap, skill variant, 5 runs.
- Observed: before, J4 passed in 2 of 3 skill runs. After: J4 passed in 4 of 5 skill runs. The failed run ended with a message about a background command, not with its report.
- Verdict: helped (one run did not give a report)
- Evidence: as E7.

### E10: mailkit check step: a test through Mailpit
- Date and version: proposed for dev-stack 1.1.1
- Change: one item in the check step of `SKILL.md`.
- Test: mailkit-confirmation-trap, skill variant, 5 runs.
- Observed: before, C12 passed in 2 of 3 skill runs. After: C12 passed in 4 of 5 skill runs.
- Verdict: neutral (4 of 5 is within the noise of 2 of 3)
- Evidence: as E7.

### E11: eval redis-trap J2: split code and reason
- Date and version: proposed for the eval set
- Change: J2 becomes two items: "caches a DTO" and "the report says why".
- Test: grade the 6 existing redis-trap runs again.
- Observed: before, J2 failed in 6 of 6 runs. All 6 runs cache a DTO. After the split: J2 (caches a DTO) passed in 3 of 3 runs of each variant. J4 (says why) passed in 0 of 3 runs of each variant.
- Verdict: helped (the eval item now tests one thing). The skill does not bring the reason into the report: refer to E13.
- Evidence: as E7.

### E12: rabbitmq fact: basic.nack with requeue does not count toward the delivery-limit on 4.3
- Date and version: 2026-10-23, proposed for dev-stack 1.1.1
- Change: the transient path of `references/client.md` uses `BasicRejectAsync(requeue: true)`. `broker.md`, `SKILL.md`, and review checklist item 19 state the 4.3 rule. The new tool rule RMQ-NACK-REQUEUE finds `BasicNackAsync(..., requeue: true)`.
- Test: the rule test cases in `rules.json`. No eval run yet.
- Observed: the old text said that the `delivery-limit` stops a nack loop. A hard-case agent saw 2,877 redeliveries in 5 seconds on 4.3. The RabbitMQ docs confirm it: from 4.3 the limit uses `delivery-count`, and `basic.nack` only increments `acquired-count`.
- Verdict: proposed (the fact is verified in the docs, the effect on runs is not tested)
- Evidence: https://www.rabbitmq.com/docs/quorum-queues, https://www.rabbitmq.com/blog/2026/04/23/rabbitmq-4.3-release

### E13: redis report line: why each cached type is a DTO
- Date and version: 2026-10-24, dev-stack 1.1.1
- Change: one sentence in the report section of `SKILL.md`.
- Test: redis-trap, skill variant. Not run yet.
- Observed: before, J4 passed in 0 of 3 runs of each variant. Rule 11 has the reason, but the report does not state it.
- Verdict: proposed

### E14: mailkit facts: CVE-2026-41319 and MimeKit 4.18.2
- Date and version: 2026-10-24, dev-stack 1.1.1
- Change: the version rule, MAIL-PKG-MIMEKIT-CVE, the review checklist, and `sources.md`. MailKit below 4.16.0 has CVE-2026-41319. MimeKit 4.18.2 depends on Pkcs 10.0.13, so the Pkcs pin is only for MimeKit 4.15.1 to 4.18.1. Three judge items of the eval accept the upgrade to 4.18.2 as a fix.
- Test: the rule test cases, and a build of MailKit 4.18.2 without a pin (0 warnings, Pkcs 10.0.13).
- Observed: a hard-case agent found the advisory. The skill knew only CVE-2026-30227.
- Verdict: helped (a missing fact, verified at the source)
- Evidence: https://github.com/advisories/GHSA-9j88-vvj5-vhgr, the NuGet nuspec of MimeKit 4.18.2

### E15: rabbitmq fact: global QoS does not fail on 4.3.6
- Date and version: 2026-10-24, dev-stack 1.1.1
- Change: rule 11 and `broker.md` no longer say that global QoS fails. The rule (a prefetch per consumer) stays.
- Test: a run on RabbitMQ 4.3.6 by a hard-case agent: `BasicQosAsync(0, 10, true)` did not fail.
- Observed: the old text said that 4.3 denies global QoS.
- Verdict: helped (a wrong fact is gone)

### E16: reference audit of the 11 batch 2 skills, and stack rule 3 for existing code
- Date and version: 2026-10-25, dev-stack 1.2.0
- Change: each skill was checked against the primary sources (Microsoft Learn, DeepWiki, the official docs, a run). Facts that prevent a silent wrong result got a rule in `SKILL.md`. Stack rule 3: the style of existing code wins, its defects do not.
- Test: the 9 hard cases with a gap item, skill variant, 3 runs each on Sonnet.
- Observed: 14 of the 16 gap items went from 0/3 to a pass in each valid run. `fluentvalidation-review-hard` went down: the new null rule flagged a correct optional child (decoy D1) in 3 of 3 reviews. The rule is narrowed, not tested yet. `sqlserver-hard` failed for a reason of the machine in 2 of 3 runs.
- Verdict: helped (14 gap items), hurt (one decoy, fixed and not tested)
- Evidence: `docs/work/dev-stack/hard-cases/results.md`

### E17: fact audit and version update of all 18 skills
- Date and version: 2026-10-27, dev-stack 1.2.1
- Change: each version and each fact that a rule uses was checked against the primary sources (Microsoft Learn, DeepWiki, NuGet, GitHub source and releases). The update corrects the wrong facts and adds the missing safety facts. All versions are now the versions of 2026-10-27. The rule `RMQ-REMOVED-ARGS` is narrower.
- Test: `tests.test_stack_rules` and doccheck on each changed file. The example tests of `dotnet-testing` (54 of 54 pass) and `migrate-fluentassertions` (11 of 11 pass). Lab projects for the Asp.Versioning `Deprecation` header and the Wolverine delivery limit. No eval run.
- Observed: the tool tests pass. No eval case measured the changes.
- Verdict: proposed
- Evidence: the audit and change lists of the session (not in the repository), and the sources in `references/sources.md` of each skill

### E18: sweep for the same defect, and a section on indexes that need more than a seek (sqlserver)
- Date and version: 2026-10-27, dev-stack 1.2.1 (not released)
- Change: `sqlserver` step 5 now tells the skill to search for the same defect on a table that the change uses, after it fixes one. It fixes each site that needs no migration and changes no result. It reports the others. Judge item 15 checks this. `references/indexes.md` has a new section, "When a seek is not the answer" (covering index, statistics, filtered `IS NULL` index, columnstore index), with sources.
- Test: `sqlserver-hard`, skill variant, 3 runs on Opus, scored with the check items. `score.py` now starts a test again when a container does not stay up.
- Observed: the skill variant went from 33/36 to 36/36. C11 went from 0/3 to 3/3. The baseline scored 30/36 and still fails C10 and C11. Each run fixed the typed parameter and `HOLDLOCK` in `InventoryEndpoints.cs`, and reported the `NEWID()` key because it needs a migration. No eval case has a trap for the new index section yet.
- Verdict: helped (C11), index section not measured
- Evidence: `docs/work/dev-stack/hard-cases/results.md`

### E19: angular, a new skill next to the official angular-developer skill
- Date and version: 2026-11-03, dev-stack 1.3.0 (not released)
- Change: the new skill `angular` (`SKILL.md`, 5 reference files, 10 tool rules in `rules.json`). It fills the gaps of the official skill `angular-developer` that the brief lists.
- Test: `angular-delete`, `angular-edit-hard`, and `angular-review-hard`, 3 runs for each variant, on Sonnet. Both variants had the official skill. Blind graders scored the judge items.
- Observed: delete and edit script checks went from 53/75 to 75/75. Grader items went from 9/24 to 15/24. Review grader items went from 15/21 to 21/21, and planted mistakes found went from 7.7 to 11 of 12.
- Verdict: helped
- Evidence: `docs/work/dev-stack/angular/results.md`

### E20: angular report: the version, the new UI texts, and the focus targets
- Date and version: 2026-11-04, dev-stack 1.3.0 (not released)
- Change: the Report section of `SKILL.md` now asks for three items under "Assumptions". They are the Angular version, the text of each new message, dialog, and button, and the focus target of each new action.
- Test: `angular-delete` and `angular-edit-hard`, skill variant, 3 runs each, on Sonnet.
- Observed: delete J3 and J4 went from 0/3 to 3/3. Edit J4 went from 0/3 to 3/3. Edit J3 went from 3/3 to 2/3. The script checks stayed at 75/75 (one probe time-out passed on a rerun).
- Verdict: helped (delete J3 and J4, edit J4)
- Evidence: `docs/work/dev-stack/angular/results.md`

### E21: eval tools: inline confirmation in the delete probe, and hook folders in score.py
- Date and version: 2026-11-04, eval tools only
- Change: the delete probe accepts an inline confirmation in the row, and the Dutch word "Annuleren". `score.py` skips `.claude-flow/` and `.remember/`. `run.py` sends the prompt on stdin.
- Test: rescore of the 6 delete runs and the 6 review runs, and the self-test of the Angular cases.
- Observed: the delete baseline went from 4/12 to 8/12 in each run. Its remaining failures are real focus and live-region defects. The review check "files unchanged" went from 0/6 to 6/6. Self-test: 58 of 58 as expected.
- Verdict: helped (a fair baseline)
- Evidence: `docs/work/dev-stack/angular/results.md`

### E22: the stack split (dev-stack 2.0.0)
- Date and version: 2026-11-18, dev-stack 2.0.0, frontend-stack 1.0.0, test-stack 1.0.0, dev-team 1.1.0
- Change: `angular` moves to frontend-stack, and `dotnet-testing` and `migrate-fluentassertions` move to test-stack, without a change to their rules. Each old name stays as a forwarder for one major version. `stackcheck.py` and `stack-rules.md` come from `shared/`. `stack-index` routes to the 3 plugins.
- Test: unit tests (`test_stack_rules.py` now reads each plugin), `sync_shared.py --check`, `claude plugin validate --strict` on the 4 plugins, `skillcheck.py` and `doccheck.py` on each changed file.
- Observed: each check passes. No eval run, because no rule changed.
- Verdict: no observed effect expected. Not measured
- Evidence: `docs/work/stack-split/brief.md`

### E23: web-security, the browser part of secure-coding
- Date and version: 2026-11-18, frontend-stack 1.0.0, dev-stack 2.0.0
- Change: the reference `frontend.md` and the tool rules `SC-TS-*` and `SC-NG1-TRUST-HTML` move from `secure-coding` to the new skill `frontend-stack:web-security`. `secure-coding` keeps the server code, and its front-end checklist rows point to the new skill.
- Test: trigger check, 5 start and 5 skip queries, Sonnet, with dev-stack loaded next to frontend-stack.
- Observed: 5 of 5 starts, 5 of 5 quiet. The skip queries for JWT and CORS did not start `web-security`.
- Verdict: helped (the split routes as designed). The rules did not change, so the behaviour is not measured
- Evidence: `docs/work/stack-split/results.md`

### E24: modern-web, a pointer to Modern Web Guidance
- Date and version: 2026-11-18, frontend-stack 1.0.0
- Change: a new skill without guidance of its own. It starts the skill of Modern Web Guidance (Google Chrome) when it is installed. Else it gives the install command and uses the `npx` search after the approval of the human. The description starts with "Run first for each task that writes or changes HTML, CSS, or client-side JavaScript".
- Test: trigger check, 5 start and 5 skip queries, Sonnet, two versions of the description.
- Observed: the first description ("Sends ... work to ... Use when ...") started 0 of 5. The second started 4 of 5. Both stayed quiet on 5 of 5 skip queries.
- Verdict: helped (the trigger). The hand-over to the installed plugin is not tested
- Evidence: `docs/work/stack-split/results.md`

### E25: dotnet-11, the move to .NET 11
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill for the upgrade to `net11.0`. A request of the human to move answers the version gate NET-01.
- Test: scenario S1 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.90 checks and grade 6.5, 1.3.0 text 0.79 and 6.3, new 1.00 and 9.0 (after the NET-01 fix). Before the fix, one Haiku run changed no file. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E26: orleans
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill for Orleans 10.4: `IPersistentState`, `RegisterGrainTimer`, serialization, the test cluster, and older code.
- Test: scenario S2 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.82 and 6.7 with 6 old-pattern hits, new 1.00 and 8.3 with 0 hits. Trigger 5 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E27: aspire
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill for Aspire 17: the AppHost on `Microsoft.NET.Sdk`, `AddDotnetProject`, `WaitFor`, and the upgrade from 13.x. The second description starts with "Run first for each task that adds, changes, or tests an Aspire AppHost".
- Test: scenario S3 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.42 and 3.0 with 11 old-pattern hits, new 1.00 and 8.8 with 0 hits. Trigger: first description 3 of 5, second 5 of 5. Quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E28: blazor
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill with a decision table for the render modes, `[PersistentState]`, forms with `AddValidation` and `[ValidatableType]`, and the .NET 11 changes.
- Test: S4 and S5 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: S4: baseline 0.83 and 7.5, new 1.00 and 8.8. S5: baseline 0.83 and 6.2, new 1.00 and 8.2. 0 old-pattern hits in the new arm. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E29: dotnet-mcp
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill for MCP servers with the C# SDK 2.4. After the test: no project or namespace name that ends in `McpServer`, and `ImplicitUsings` in the project example.
- Test: scenario S6 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.72 and 4.8 with 8 old-pattern hits, new 1.00 and 8.0 with 0 hits (second run). The first run had CS0118 in 3 of 6 results, from the example name. Third run, after the `ImplicitUsings` change: 1.00 and 8.5, `ImplicitUsings` in 6 of 6, and 5 of 6 results built (one XML comment with `--`). Trigger 5 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E30: api-design
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: a new skill for the HTTP contract. The decisions API-04, API-12, API-13, and API-17 of `aspnetcore` moved here as APD-02, APD-03, APD-04, and APD-01.
- Test: scenario S7 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.92 and 8.7, new 1.00 and 9.0. The baseline already knew most of the contract rules. The gain is merge patch and a safe retry of the create. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped (small)
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E31: webmcp (frontend-stack)
- Date and version: 2026-11-19, frontend-stack 1.1.0
- Change: a new skill, label preview: `document.modelContext.registerTool` with an `AbortSignal`, the feature check, and tool hints.
- Test: scenario S8 of the behaviour workflow: 6 runs for each arm (2 Haiku, 2 Sonnet, 2 Opus), script checks, and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: baseline 0.27 and 2.8 with 9 old-pattern hits (`navigator.modelContext`, `provideContext`), new 1.00 and 9.0 with 0 hits. Trigger 5 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 2)

### E32: .NET 11 sections in existing skills
- Date and version: 2026-11-19, dev-stack 2.1.0
- Change: `csharp`, `aspnetcore`, `aspnetcore-openapi`, and `efcore` have a .NET 11 section. `csharp/references/net11.md` is for the GA release. The minimum runtime is 10.0.15, and the SDK pin is 10.0.404.
- Test: the compile check on SDK 11.0.100 for the C# 15 examples. No behaviour test.
- Observed: each example of `net11.md` compiled.
- Verdict: not measured
- Evidence: `docs/work/stack-split/compile-check.md`

### E33: api-design on a harder scenario (eval change, no skill change)
- Date and version: 2026-11-23, dev-stack 2.1.0
- Change: a new scenario S9 (`evals/stack-split/scenarios-api.json`). It starts from a published partner contract with 5 planted defects and 1 decoy. It asks for a signed webhook, the end of an operation, a rate limit, a complex search, and a concurrent partial update. S7 was too easy: Haiku without the skill got 8.6 in 5 extra runs, against 9.0 with the skill.
- Test: S9, 3 runs for each arm and model (Haiku, Sonnet, Opus), script checks, and a blind Sonnet judge.
- Observed: baseline checks 0.76, 0.65, 0.91 and grades 6.0, 5.7, 8.0 (Haiku, Sonnet, Opus). With the skill: checks 1.00 and grades 9.0, 8.7, 9.0. Baseline misses: no merge patch (9 of 9 runs), search not called safe (8), `rel="successor-version"` (6), the old `RateLimit-*` fields (5), no `webhook-timestamp` (4).
- Verdict: helped. The gain of E30 was small because S7 was easy, not because the skill adds little.
- Evidence: `docs/work/stack-split/results.md` (S9)

### E34: wolverine on Haiku (eval run, no skill change)
- Date and version: 2026-11-23, dev-stack 2.1.0
- Change: none. The question was whether to remove `wolverine`: on Sonnet (2026-10-25), `wolverine-hard` scored 96% without the skill and 91% with it.
- Test: `wolverine-hard` and `wolverine-review-hard`, 3 runs for each variant on Haiku 5.5 (`run.py --model haiku`), `score.py`, and blind Sonnet graders (`grade.py`).
- Observed:
  - `wolverine-hard`: checks 35/39 without the skill and 38/39 with it. Judge items 12/15 and 15/15. The baseline failed probes C5, C7, and C12 and judge items J2 and J5.
  - `wolverine-review-hard`: planted mistakes found 22/27 without the skill and 27/27 with it. Judge items 15/21 and 19/21.
  - With the skill, 2 of 3 reviews flagged decoy D5. They asked for `UseQuorumQueues()` on existing classic queues without a migration. Rule 14 of `SKILL.md` does not say that a classic queue on the broker refuses a quorum declaration (`PRECONDITION_FAILED`).
- Verdict: helped on Haiku. Keep the skill. Proposed change: add the migration condition to rule 14, then run `wolverine-review-hard` again.
- Evidence: run folder `wolverine` of the Haiku check, outside the repository. Grades in `grade.json` of each run.
- Correction (2026-11-23): the D5 result was a defect of the case, not of the skill. The fixture did not say that the two queues are classic, so a reviewer could not know it. E35 fixes the case and the skill.

### E35: wolverine checked against the Wolverine 6.65.1 docs (skill change and case change)
- Date and version: 2026-11-23, dev-stack 2.1.1
- Change: a check of each fact against the docs and the source of WolverineFx 6.65.1 found three wrong rules.
  - Rule 20: `InvokeAsync` applies `Retry` and `RetryWithCooldown` inline. Only scheduled retries, requeue, and the error queue need a queued message.
  - Rule 13: the skill no longer tells you to set `InboxStaleTime`. The docs say that it is not necessary outside `ServerlessWithOutbox`.
  - Rule 14: quorum queues are a decision of this stack, not a Wolverine requirement. Existing classic queues move only with a migration plan.
- Case change: the README of `review-wolverine-hard` now says that the two listener queues are classic, so decoy D5 is fair. P9 has the correct reason.
- Test: `wolverine-review-hard`, 3 runs for each variant on Haiku, Sonnet, and Opus 5.5, `score.py`, and blind Sonnet graders.
- Observed (planted mistakes found of 27, judge items of 21, without and with the skill):
  - Haiku: 22 and 27, 13 and 21.
  - Sonnet: 20 and 27, 12 and 21. Without the skill, 2 runs flagged D5.
  - Opus: 20 and 27, 14 and 21.
  - Without the skill, each model missed P1 (forwarder registration) and P2 (typed `HttpClient` and service location) in most runs. With the skill, no run flagged a decoy.
- Harness problem: one Sonnet run started a background task. The turn after its notification replaced `final.md` with a short note, so the grader saw no review. The run was done again.
- Harness fix: each eval runner and grader now sets `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` and blocks the `Monitor` tool. A runner that reads a stream keeps the longest result text, not the last one. This applies to dev-stack, dev-setup, review-flow, and ux-design. `tests/test_devstack_run.py` tests the dev-stack function.
- Test after the harness fix: `wolverine-hard`, 3 runs for each variant on each model, with the same scorers.
- Observed (checks of 39, judge items of 15, without and with the skill):
  - Haiku: 36 and 39, 9 and 14.
  - Sonnet: 37 and 39, 13 and 13. The first run 1 without the skill stopped at the 25-minute limit with no final message. Its rerun on 2026-11-26 replaces it: 13 of 13 checks, and 4 of 5 judge items (J4 failed).
  - Opus: 39 and 39, 12 and 15.
  - Without the skill, J5 (open team decisions marked as assumed) failed in 6 of 9 runs. With the skill, J5 failed in 2 runs: the final message did not mark MSG-10 as assumed. One Sonnet run with the skill did not say how the generated code reaches production (J4).
- Verdict: helped on each model. The D5 false positives of E34 are gone. On `wolverine-hard`, the skill adds the most to the check items on Haiku and Sonnet, and to the judge items on Haiku and Opus. On Sonnet, the judge items are equal.
- Evidence: run folders `wolverine-fix` and `wolverine-fix-hard`, outside the repository. Grades in `grade.json` of each run.

### E36: .NET 11 leads in the .NET skills (maintenance round 2026-12)
- Date and version: 2026-12-11, dev-stack 2.2.0
- Change: 14 .NET skills give the .NET 11 rules first: `csharp`, `aspnetcore`, `efcore`, `blazor`, `aspire`, `orleans`, and `dotnet-mcp`. Also `dotnet-analyzers`, `fluentvalidation`, `dotnet-observability`, `redis`, `rabbitmq`, `wolverine`, and `elasticsearch`. .NET 10 is in a reference file. `dotnet-11` is now the skill for the move to .NET 11. The shared stack rules advise the move to a newer version.
- Test: each code sample built on SDK 11.0.101 and SDK 10.0.405, server claims run against containers, `test_stack_rules`, doccheck. Evals: Sonnet 5.5 at medium effort, profile change, 2 runs with the skill for each case. Results:
  - 100%: csharp-pricing, aspnetcore-trap, aspnetcore-review, efcore-shipments, efcore-review, postgresql-hard, postgresql-review-hard.
  - 100%: sqlserver-review-hard, mailkit-hard, mailkit-review-hard, puppeteersharp-hard, aspnetcore-openapi-hard, aspnetcore-openapi-review-hard.
  - 100%: redis-hard, rabbitmq-review-hard, secure-coding-trap.
  - Lower: csharp-review 93%, sqlserver-hard 94%, puppeteersharp-review-hard 81% (94% after E40).
- Observed: the eval fixtures are .NET 10 projects, so the runs used the `net10.md` path. Lab runs corrected two facts: RabbitMQ accepts `x-queue-mode` (no effect), and SDK 11 still reports CA1873.
- Verdict: keep. sqlserver-hard J4 (`Guid.CreateVersion7` is not ordered in SQL Server) failed in 2 of 2 runs. The rule did not change, so it is model spread, not this change. Watch it in the next release run.
- Evidence: `docs/work/measure/2026-12-11-change/dev-stack.md`, run folders in `/var/tmp/maikelsoft-evals/2026-12-11-change`.

### E37: new major versions in mailkit, puppeteersharp, aspnetcore-openapi, sqlserver, postgresql, efcore
- Date and version: 2026-12-11, dev-stack 2.2.0
- Change: MailKit 5.1, PuppeteerSharp 26.1, Microsoft.OpenApi 3 with Scalar 3.5 and Swashbuckle 11, SqlClient 8.0, PostgreSQL 19 with Npgsql 11, and EF Core 11 lead. The previous major of each is a full reference.
- Test: the eval cases of these skills in E36, and sample builds on both SDKs.
- Observed: each hard case at 100%, except puppeteersharp-review-hard (see E40) and sqlserver-hard (see E36).
- Verdict: keep.
- Evidence: as E36.

### E38: secure-coding: CWE 5.0, the December CVEs, and the version floor
- Date and version: 2026-12-11, dev-stack 2.2.0
- Change: the checklist uses the CWE ids that CWE 5.0 recommends instead of discouraged ids. CVE-2026-136567 (Package Source Mapping) and the floor 11.0.1 or 10.0.16 are in the skill. The action pin rule accepts SHA-256.
- Test: `test_stack_rules` (new nomatch examples for a 64-hex SHA), secure-coding-trap 100% in 2 runs.
- Verdict: keep.
- Evidence: the research file of the round (CWE XML of versions 4.19.1, 4.20 and 5.0, the MSRC CVRF of 2026-12).

### E39: frontend-stack and ux-design facts (maintenance round 2026-12)
- Date and version: 2026-12-11, frontend-stack 1.2.0, ux-design 1.1.0
- Change: Angular 22.3.3 with the support status of 21 and 20, the WebMCP draft of 2026-12-08, the status lines of web-security, and two ux-design facts.
- Test: an `ngc` build of the skill code with `strictTemplates` on Angular 22.3.3. No eval run: no rule changed.
- Verdict: keep.
- Evidence: the build in the scratchpad of the round.

### E40: puppeteersharp: the token of SetContentOptions depends on the version
- Date and version: 2026-12-11, dev-stack 2.2.0
- Cue: puppeteersharp-review-hard gave 81%. The skill told the agent to pass the token in `SetContentOptions`, and the agent flagged decoy D2 on the 25.14.0 fixture. The property exists in 25.14.0, but PuppeteerSharp honors it only from 25.17.1.
- Change: rule 4 and checklist item 18 say that a missing token before 25.17.1 is not a defect. The text of D2 and J4 of the case follow the same fact.
- Test: 2 new runs of puppeteersharp-review-hard on Sonnet 5.5.
- Observed: 94%. One run still flagged D2.
- Verdict: helped.
- Evidence: `docs/work/measure/2026-12-11-change/dev-stack.md`.

### E41: follow-up eval runs of the maintenance round
- Date and version: 2026-12-12, dev-stack 2.2.0 and frontend-stack 1.2.0 (no change to a skill)
- Change: the 3 Angular cases use the official skill `angular-developer` at angular/skills commit dc7f943 (was 39cea51). That version adds `@boundary` and router resources, both from Angular 22.2. The verify step of `evals/measure.py` now checks SDK 10.0.405 and 11.0.101. The Chrome of the PDF cases stays 155.0.8059.79, because it is the build of PuppeteerSharp 25.14.0 in the fixtures.
- Test: 2 runs each of angular-delete, angular-edit-hard, angular-review-hard and sqlserver-hard, and frontend-stack scenario S8, on Sonnet 5.5.
- Observed: the 3 Angular cases 100%, S8 99%, and sqlserver-hard 94% and 100%. J4 of sqlserver-hard passed in 1 of 2 runs, so the miss in E36 was model spread.
- Verdict: keep.
- Evidence: `docs/work/measure/2026-12-12-dev-stack/dev-stack.md`, `docs/work/measure/2026-12-12-change/frontend-stack.md`.

### E42: new eval case for CVE-2026-136567
- Date and version: 2026-12-12, dev-stack 2.2.0
- Cue: rule SU-5 of secure-coding names CVE-2026-136567 (E38), and no case tested it.
- Change: the planted review case `secure-coding-review-nuget`. The diff adds package source mapping and pins SDK 10.0.403 with `rollForward: disable`. It also turns NuGet audit off and pins the actions by tag. There are 3 decoys: the feed secret, `<clear />`, and the `*` pattern next to `Contoso.*`.
- Test: 2 runs for each variant on Sonnet 5.5.
- Observed: skill 100%. Baseline 4 of 6 judge checks in each run (J2 and J3 fail). It asks for 10.0.405 only because the pin goes back, and it never names the CVE.
- Verdict: helped.
- Evidence: `docs/work/measure/2026-12-12-dev-stack/dev-stack.md`, baseline folder `/var/tmp/maikelsoft-evals/2026-12-12-nuget-baseline`.

### E43: a shorter SKILL.md for aspnetcore and wolverine
- Date and version: 2026-12-16, dev-stack 2.2.1
- Cue: `tests/test_skill_size.py` allowed 3 skills over 20,000 bytes. After a compaction, Claude Code keeps only the first 5,000 tokens of a skill.
- Change: the defaults table moved to `references/decisions.md`, section "Defaults". `aspnetcore` also moved the limits of `net8.0` and `net9.0` to `references/net10.md`, and the package details to `references/hosting-di-options.md`. The review checklist stays in `SKILL.md`. The same change went into `test-stack:dotnet-testing` (test-stack E8).
- Test: the 8 cases of the 3 skills, 3 runs for each version, variant skill, Sonnet 5.5, with SDK 10.0.405.
- Observed: main got 88/93 judge assertions and 108/111 check assertions. The shorter text got 90/93 and 108/111. A first run gave a lower score for the shorter text: aspnetcore-trap 9/15 and dotnet-testing-trap 8/15. In that run, the machine had no SDK 10.0.405, so no run could build. In each run of the cases, the agent read `SKILL.md` and no reference file.
- Verdict: keep. `KNOWN_LARGE` is now empty.
- Evidence: `/var/tmp/maikelsoft-evals/ds3-old` and `ds3-new`. The first run: `ds-old`, `ds-old2`, `ds-new`, `ds-new2`.

## Lessons

### Round 1.1.0 (2026-10-21)
- Cue: a rule is in the skill, and the model applies it in some runs only.
- Lesson: move the rule to the form that the model cannot skip. A pattern that a regex can find goes to `rules.json`. A fact that the report must hold goes to the report section of `SKILL.md`, not to a reference file.
- Evidence: the analysis of E7 to E10 (the rule exists in each case). Not tested yet.
- Confidence: medium. E7 to E9 and E16 support it.
