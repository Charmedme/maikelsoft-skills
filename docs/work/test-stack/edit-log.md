# Edit log: test-stack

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

Entries for `dotnet-testing` and `migrate-fluentassertions` before test-stack 1.1.0 are in `docs/work/dev-stack/edit-log.md`.

### E1: playwright
- Date and version: 2026-11-21, test-stack 1.1.0
- Change: a new skill for Playwright 1.65 with 3 guides. The guides are TypeScript, .NET (MSTest 4 with `Microsoft.Playwright.MSTest.v4`, or xUnit v3), and Playwright MCP or `playwright-cli`. The .NET code comes from the compile check.
- Test: scenarios S1, S2, and S3 of the behaviour workflow. Each arm had 6 runs (2 Haiku, 2 Sonnet, 2 Opus), with script checks and a blind judge. Also the trigger check (5 start and 5 skip queries, Sonnet).
- Observed: S1 1.00 and 8.7 (baseline) against 1.00 and 9.0 (new). S2 0.71 and 4.5 against 1.00 and 9.0. S3 0.77 and 4.8 against 0.98 and 7.5. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped (S2, S3). No observed effect on S1
- Evidence: `docs/work/stack-split/results.md` (phase 3)

### E2: playwright rules 16 and 17: pinned versions in permission rules, and the boundary sentence in the docs
- Date and version: 2026-11-21, test-stack 1.1.0
- Change: rule 16 names the permission rules of `.claude/settings.json`. Rule 17 asks for the sentence "Playwright MCP is not a security boundary" in the setup docs.
- Test: the 6 new-arm runs of S3 again, with the changed text.
- Observed: before, 1 of 6 runs did not write the sentence. After, 6 of 6 wrote it, and no run used `@latest` outside a `deny` rule. Grade 7.5 before, 7.8 after. The first `@latest` hit was in a `deny` rule, so it was not a real miss.
- Verdict: confounded (one rerun of 6 runs, a small change)
- Evidence: `docs/work/stack-split/results.md` (phase 3)

### E3: reqnroll
- Date and version: 2026-11-21, test-stack 1.1.0
- Change: a new skill for Reqnroll 3.3.4 on MSTest 4 or xUnit v3, with the Gherkin rules. It has Playwright hooks with a browser context for each scenario, and the move from SpecFlow.
- Test: scenarios S4 and S5 of the behaviour workflow, and the trigger check.
- Observed: S4 0.80 and 5.0 (baseline) against 1.00 and 8.3 (new), with the second judge. S5 0.96 and 8.3 against 1.00 and 8.0. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped (S4). No observed effect on S5: the models write good Gherkin without the skill
- Evidence: `docs/work/stack-split/results.md` (phase 3)

### E4: dotnet-testing xUnit v3 part
- Date and version: 2026-11-21, test-stack 1.1.0
- Change: `references/xunit-v3.md`, framework routing in `SKILL.md`, decisions TEST-19 and TEST-20, and 4 rules (`TST-XUNIT-V2-PKG`, `TST-XUNIT-ABSTRACTIONS`, `TST-XUNIT-COLLECTION-PARALLEL`, `TST-DATATESTMETHOD`).
- Test: scenarios S6 and S7, and the trigger check.
- Observed: S6 0.64 and 2.8 (baseline) against 1.00 and 9.0 (new). S7 0.47 and 2.8 against 1.00 and 9.0. The text of dev-stack 1.3.0 gave 0.69 and 3.5, and 0.47 and 3.2. Trigger 4 of 5, quiet 5 of 5.
- Verdict: helped
- Evidence: `docs/work/stack-split/results.md` (phase 3)

### E5: dotnet-testing MSTest 4 changes
- Date and version: 2026-11-21, test-stack 1.1.0
- Change: MSTest 4.5.3, the `decimal` `DataRow` rule (also `int` values), MSTEST0084 to 0089, and `dotnet test --no-build` on Microsoft.Testing.Platform.
- Test: scenario S8.
- Observed: baseline 0.85 and 7.3, the text of dev-stack 1.3.0 1.00 and 9.0, new 1.00 and 9.3. No run of the 1.3.0 arm or the new arm wrote a `decimal` `DataRow`.
- Verdict: no observed effect against the 1.3.0 text
- Evidence: `docs/work/stack-split/results.md` (phase 3)

### E6: .NET 11 leads in test-stack (maintenance round 2026-12)
- Date and version: 2026-12-11, test-stack 1.2.0
- Change: `dotnet-testing`, `reqnroll`, and `migrate-fluentassertions` use .NET 11 for new test projects, with .NET 10 in a reference. `playwright` covers Playwright 1.66.0 (npm) and 1.65.2 (NuGet).
- Test: each sample built and ran on SDK 11.0.101 and 10.0.405. That is 54 of 54 dotnet-testing tests, the Playwright samples in Chromium, and the Reqnroll bindings. No eval run of the stack-split sets in this round.
- Verdict: keep.
- Evidence: the build folders in the scratchpad of the round.

### E7: eval run of the stack-split scenarios after the maintenance round
- Date and version: 2026-12-12, test-stack 1.2.0
- Change: none. This entry gives the eval run that E6 did not have.
- Test: scenarios S1 to S8 of `evals/stack-split/scenarios-p3.json`, 2 runs of the arm new each, on Sonnet 5.5.
- Observed: S1 to S8 at 98% or 99%. The run did not repeat the baseline.
- Verdict: keep.
- Evidence: `docs/work/measure/2026-12-12-change/test-stack.md`.

### E8: a shorter SKILL.md for dotnet-testing (not kept)
- Date and version: 2026-12-16, test-stack 1.2.0
- Change: the defaults table moved to `references/decisions.md`. This was one change with `aspnetcore` and `wolverine`.
- Test and observed: dev-stack E43. dotnet-testing-trap got 10/12 on main and 8/15 with the shorter text. The report then did not explain the FluentAssertions 7 problem with MSTest 4.
- Verdict: not kept.
- Evidence: `docs/work/dev-stack/edit-log.md`, E43.

## Lessons

### Round test-stack 1.1.0 (2026-11-21)

- Cue: a judge grades code against facts that a compile check proved.
- Lesson: put each compile-checked fact that changes a verdict into the judge key of each scenario that touches it. One missing fact made the judge call correct code a build error.
- Evidence: E3. The S4 grade went from 5.3 to 8.3 with the second judge, and the other arms did not change.
- Confidence: high
