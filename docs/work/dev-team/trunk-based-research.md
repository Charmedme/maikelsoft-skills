# Research: trunk-based development for the build flow

Date: 2026-12-28. Status: research. The brief `docs/work/dev-flow/3.4.0/brief.md` has the decisions. It is for a trunk mode in `dev-team` and `dev-flow`.

Marks:

- **source**: the linked page says it. We read the page on 2026-12-28.
- **own data**: a record of this repository, or the retrospective of a large .NET project of the owner of 2026-12-28.
- **proposal**: our conclusion. No source says it in this form.

## Contents

- Summary
- What this repository has now
- What the sources say
- Where the sources do not agree
- Proposed workflow
- What changes in the plugins
- Limits of this research

## Summary

- Trunk-based development means that each small, complete change goes to the trunk at least one time each day. The trunk can go live after each change.
- Two forms are correct: a push straight to the trunk, and a branch of one owner that lives for hours, at most two days.
- The story is not the unit of integration. A story gives more than one change, and each change can go live alone.
- With coding agents, the build and the review become the limit, not the code. The answer of the sources is a fast local check, an independent review agent, and one change at a time into the trunk.

## What this repository has now

| Part | State | Source |
|------|-------|--------|
| Branching model | `GIT-01` recommends trunk-based work with short branches and pull requests. No skill applies it. | `docs/work/dev-team/defaults-catalog.md` |
| Size of a change | `GIT-05` gives a soft limit of about 400 changed lines | the same file |
| Good stories | The refine pass checks INVEST | `shared/refine.md` |
| Small steps | `dev-flow:build` builds and commits one rule at a time, but it integrates at the end | `plugins/dev-flow/skills/build/references/build.md` |
| Small tasks | No skill has SMART or a rule that a task can go live alone | a search of `plugins/` and `shared/` |
| Integration | `dev-team` never pushes, and ends with one pull request for the item | `plugins/dev-team/skills/deliver-story/SKILL.md` |

The gap is not the build of one rule. The gap is the step from one finished rule to the trunk.

## What the sources say

### Size and split

- Work in batches of hours to a few days, and merge at least one time each day (source: [DORA, working in small batches](https://dora.dev/capabilities/working-in-small-batches/)).
- DORA says that small batches make the positive effect of AI on product performance larger. They also work against the less stable delivery that AI can cause (source: the same page).
- INVEST is for stories and SMART is for tasks (source: [Bill Wake, INVEST in Good Stories, and SMART Tasks](https://xp123.com/invest-in-good-stories-and-smart-tasks/)).
- One change does one thing, has its tests, and keeps the system in a working state. About 100 lines is usually reasonable, and 1,000 lines is usually too large (source: [Google, Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html)).
- One pull request for one story is a mistake in thinking. A story can give a refactoring, then a function, then a second refactoring (source: [Short-lived feature branches](https://trunkbaseddevelopment.com/short-lived-feature-branches/)).

### Straight to the trunk, or a short branch

- Straight to the trunk fits a small team with a fast build. Each person runs the full build before the push (source: [Committing straight to the trunk](https://trunkbaseddevelopment.com/committing-straight-to-the-trunk/)).
- A short branch has one developer with their own agents, and lives at most two days. One developer has one such branch in progress (source: [Short-lived feature branches](https://trunkbaseddevelopment.com/short-lived-feature-branches/)).
- A half-finished branch does not merge into another branch. Work meets only in the trunk (source: the same page).
- DORA links better results to three or fewer active branches, and to a merge each day (source: [DORA, trunk-based development](https://dora.dev/capabilities/trunk-based-development/)).

### Unfinished work

| Technique | Use it when |
|-----------|-------------|
| Keystone: add the entry point last | The new part has one entry, for example a route or a button. This is the first choice ([Continuous Integration](https://martinfowler.com/articles/continuousIntegration.html)). |
| Feature flag | A keystone is not possible. Remove the flag soon after the release (the same article). |
| Branch by abstraction | A part with many users gets a replacement ([Branch by abstraction](https://trunkbaseddevelopment.com/branch-by-abstraction/)). |
| Parallel change (expand, migrate, contract) | A contract or a schema changes in a way that breaks its users ([Parallel change](https://martinfowler.com/bliki/ParallelChange.html)). |

### Review and checks

- Run the tests before the commit. A heavy review process makes people collect large changes (source: [DORA, trunk-based development](https://dora.dev/capabilities/trunk-based-development/)).
- Review directly when the change is ready. Do not start a new task during the wait (source: the same page).
- When AI writes the code, an independent agent leads the review: a separate session with its own instructions. The review takes minutes or less. People review the intent and the decisions, and take samples (source: [Continuous code review](https://trunkbaseddevelopment.com/continuous-review/)).
- Two changes can merge without a conflict and still break each other. Only a build with tests on the combined code finds this (source: [Committing straight to the trunk](https://trunkbaseddevelopment.com/committing-straight-to-the-trunk/)).
- With many agents, each agent runs only the tests that its change can affect, and CI runs the full suite (source: the same page).
- When CI fails, stop. Repair it at once, or revert the change when a repair takes more than a few minutes (source: [DORA, trunk-based development](https://dora.dev/capabilities/trunk-based-development/)).

### Own data

- Agents waited for scripts during 82% of their active time. About 54% of that wait was the queue for one machine lock, as an estimate (own data).
- The review was 7% of the time, and it found a deploy step that could run two times (own data).
- Each story landed as one block after its last slice. One merge had conflicts in ten files (own data).

## Where the sources do not agree

| Question | Positions | Our choice (proposal) |
|----------|-----------|-----------------------|
| Review before or after the push | DORA: directly, before the merge. [Ship / Show / Ask](https://martinfowler.com/articles/ship-show-ask.html): some changes need no review before the merge. trunkbaseddevelopment.com permits both. | Before the push. The owner asks for this on 2026-12-28, and the review is a small part of the time. |
| Full suite before the push | The classic rule: the full build. For many agents: only the affected tests, and the full suite in CI. | The full suite when it takes less than about 2 minutes. Else the affected tests before the push, and the full suite in CI and at the end of the story. |
| Horizontal or vertical split | Google permits both. DORA starts at the service or API layer. | Vertical when possible. A layer first only with a keystone. |

The owner chose the review before the push on 2026-12-28. The home-level `CLAUDE.md` of the owner still says that reviews run after the push.

An earlier design is in the repository werkprocessen-handleiding (`ontwerp/git/git-flows.md`). It compares seven Git methods for five work processes. It does not permit a push straight to the trunk, because each merge has the approval of a person. The decision of 2026-12-28 replaces that rule for trunk mode, except in the Autonomous process.

## Proposed workflow

This whole section is a proposal.

### 1. Split the story into tasks

The plan has one row for each task. Each task is SMART:

| Letter | Rule for a task |
|--------|-----------------|
| Specific | It names one behaviour and the rules of `spec.md` that it finishes. |
| Measurable | It names the test or the command that proves the result. |
| Achievable | One agent can finish it in one session, with about 400 changed lines or fewer. |
| Relevant | It names the acceptance criterion that it serves, or the task that it prepares. |
| Time-boxed | It reaches the trunk on the same day. Split a task that does not fit. |

Each task also answers one question: "Can the trunk go live after this task alone?" The row names the technique that hides unfinished work, or says "complete".

### 2. Do this loop for each task

1. Get the newest trunk.
2. Write and lock the tests of this task only. Tests of later tasks do not go to the trunk, because they still fail.
3. Build until the tests pass.
4. Run one check command: build, format, affected tests, and locked tests.
5. A new agent reviews the diff of the task against the spec and the design. `riskcheck.py` adds the security review when it finds a risk.
6. Repair the blocking findings one time, and run the check command again.
7. Rebase on the trunk. When the trunk moved, run the check command again on the combined code.
8. Push. Only the lead session pushes, one task at a time.
9. Look at CI before the next push. A red run comes first: repair it or revert it.

### 3. Close the story

After the last task, run the full suite, the held-back tests, and the mutation check. Then turn on the entry point, update the docs, and give the final report.

### 4. Select the route to the trunk

| Situation | Route |
|-----------|-------|
| Default | Straight to the trunk |
| Branch protection, or a rule of the project | A short branch for each task, with a pull request that merges on green CI |
| A push that deploys by itself | Straight to the trunk, after the full checks of the project |
| Two agents at the same time | One worktree for each task. The lead integrates one at a time. |

A short branch holds one task, has one owner, and goes away after the merge. It lives for hours, at most two days.

## What changes in the plugins

| Plugin | Change |
|--------|--------|
| `dev-team` | The packages become SMART tasks. The loop goes from "all, then one gate" to "land each task". G2 closes the story. |
| `dev-flow` | The commit of each rule can go to the trunk after its check and review. |
| `dev-setup` | `delivery.md` gets the trunk, the route, and the check command. The CI check for locked tests also runs on a push. |
| `shared/` | One file with the task rules and the loop, so that solo and team use the same text. |

## Limits of this research

- The numbers of DORA for branches and merges come from its surveys of 2016 and 2017. A survey shows a relation, not a cause.
- We found no controlled study that compares a review before and after the push.
- The advice for coding agents comes from practitioners. It is recent, and no study in this research measured it.
- A review for each task can cost more time than one review for each story. The speed baseline must measure this before the mode becomes a default.
