# Handover: skills and workflow improvement

Date: 2027-01-02. Branch: `work/skills-next`. All open work is on this branch. Only `main` exists beside it.

## Goal of the owner

The quality of the flow is good, but its speed is not. The owner wants a final version that works well, with an objective proof. The target is 40% less time with the same score on hidden tests.

## What is on this branch

| Part | Files | State |
|------|-------|-------|
| One check command | `shared/checks.py`, `shared/checks_*.py`, `tests/test_checks.py`, `tests/test_checks_base.py` | Phase 1 is done. Read `phase-1.md` |
| Trunk mode | `shared/land.py`, `shared/trunk-mode.md`, `tests/test_land.py` | Built. No agent used it on a real story yet |
| Questions in `/setup` | `plugins/dev-setup/skills/setup/references/` | Built. Not tried in a real project |
| Approved brief | `docs/work/dev-flow/3.4.0/brief.md` | Approved on 2026-12-28 |
| Research | `docs/work/dev-team/trunk-based-research.md` | Done |
| Speed test | `docs/work/dev-flow/3.4.0/speed-test.md` | Failed. Read the causes first |
| ICM test | `docs/work/icm/`, `evals/icm/` | Stopped by the owner on 2026-12-22. A record only. Do not continue it |

The two skill variants of the ICM test are patches in `docs/work/icm/arms/`. They apply on commit `5cd3600`. They are not part of the plugins.

No plugin has a higher version yet, and no part is on `main`. The planned versions are `dev-flow` 3.4.0, `dev-team` 1.3.0, and `dev-setup` 1.2.0.

Two reviewers read the work.

The second reviewer found 8 blocking faults in trunk mode. All have a fix and a test. A new agent checked the last 2 fixes in phase 1. The fix for a conflict in an open log file was correct. The fix that cancels an approval had 3 gaps, and they have a fix and a test now.

## Phase 1: repair the check command (done 2027-01-02)

The result is in `phase-1.md`. These were the points:

1. Find the solution. Use the nearest solution that contains the changed projects, also when the repository has more than one. The evidence is in `speed-test.md`.
2. Report only new failures. Compare with a baseline of the base commit for warnings, tests, and format.
3. Check the format of changed files only.
4. Make the affected tests the default during the work. Keep one full run at the end. The option `--affected` must not depend on the memory of the agent.
5. Prevent the stop at 2 minutes. Tell the agent to set the timeout of the Bash tool, or let the script work in parts.
6. Add a rule for a change that uses a database. It needs at least one test on the real engine.
7. Practise only with `dash-product-code` and `dash-audit-range`. First run one story one time with the new version. Read the log of the run. Did the agent use the affected tests? Did the command work the first time?

Done when the agents use the fast check, and the command does not fail without a reason. The expected cost is $3. Ask the owner before you spend more.

Trunk mode uses the same command. Run its tests again after each change.

## Phase 2: the proof

The owner asked for an objective test. This design is a proposal. The owner did not approve it yet.

Read `phase-2-proposal.md` first. It has the facts from the preparation, and it changes the order of the steps.

1. Freeze the version. A later change starts the proof again with other stories.
2. Use new stories: some from a project with fast tests, and some from a project with slow tests. Report the two groups apart.
3. Run old and new in turns, with the same model, on a quiet machine. Old is `main` at `fcf141e`.
4. The hidden tests give the score. A new agent reviews the code and does not know the version.
5. Count each run, also a slow or failed run. Add no runs later.
6. Proposed limits for speed: 40% faster with slow tests, and not slower with fast tests. Limits for quality and cost: no more runs with a fault, and no higher cost for each story.
7. Proposed size: 4 stories with 4 runs for each version, 32 runs. The estimate is $50 and 7 hours, without the work to make the stories.

Show the stories and the cost to the owner before the start.

## After that

1. A brief for the Kanban work process. The owner chose Kanban first.
2. `/grill` as a skill of its own.
3. `/retro`. Use the skill of Matt Pocock as the example (`mattpocock/skills`, `skills/engineering/retro`, MIT licence, keep the notice). A person starts it. It measures first, and each proposal names a moment of the session. A mechanical mistake becomes a check, and a judgement becomes a rule for the reviewer. Add a category for waiting time, and support sessions with many agents. Draft scripts: `docs/work/dev-team/retro-drafts/`.
4. `test-stack`: a section "why a test is red only in CI". Known causes:
   - a short regex limit on a slow runner
   - a helper that makes incomplete state
   - a form that is not there yet
   - an event of the setup itself
   - a connection that a network change broke
5. Other speed ideas:
   - search in the decision files, and do not read them in full
   - one file for each decision
   - a route by risk
   - a list of the commands that wait for a permission
6. Other code workflows: Git flow, GitHub flow, and Microsoft Release Flow.
7. Clean-up of the repository. Ask the owner before each deletion:
   - `skillcheck.py` gives 9 errors in 6 skills: `doc-readme`, `blazor`, `dotnet-testing`, `brand-rules`, `web-accessibility`, and `claude-design`. Some can be faults of the checker.
   - The READMEs of `dev-team`, `dev-docs`, and `ux-design` have an old status line.
   - 11 skills only forward an old name.
   - `build_site.py` in `docs/work/dev-docs/manual-and-sites/sources/` has an old folder path.
8. An audit of all 10 plugins with `plugin-audit`. Start with `dev-flow` and `dev-team`. Give a ranked list, and fix only what the owner selects.

## Decisions of the owner

- Code workflows (trunk, Git flow, Release Flow) and work processes (Scrum, Scrumban, Kanban, Autonomous) are separate settings.
- Trunk mode: small SMART tasks, and each task works on its own. An independent review comes before each push. The lead session can push to the trunk, but not in Autonomous.
- The local checks are the gate of trunk mode. CI on each push is an option, because a private repository can pay for each minute.
- The manual of the work processes is in another repository of the owner. It still says that an agent never pushes to the trunk. Change it after the release.
- A merge to `main` with a higher version is a release. Ask the owner first.

## Rules for the work

- `main` has branch protection with 4 checks, so a change goes through a short pull request. Do not open one before the owner agrees.
- Keep all work on this branch. Do not make other branches on the remote.
- At most 2 agents work at the same time. An independent agent reviews before a push to `main`.
- No `Co-Authored-By` line in commits. Files stay under 500 lines.
- This repository is public. Do not write names, paths, or data of private projects in it.
- Markdown follows `shared/language.md`. Use `CLAUDE.md` and `docs/development.md` for the commands.

## Set up the other machine

1. Install Python 3.12 or later, .NET SDK 10 and 11, Docker, Node, the GitHub CLI, and Claude Code. Sign in to GitHub and Claude.
2. Clone the repository and check out `work/skills-next`.
3. Run `python3 -m unittest discover -s tests`. Without the Chromium browser of Playwright, 8 UX tests do not pass: 7 errors and 1 failure. All other tests must pass. The dashboard project needs .NET SDK 10. The suite looks for it in `~/.dotnet` first.
4. Run `python3 scripts/sync_shared.py --check`.
5. Run `python3 evals/delivery/suite.py setup dashboard`. Then run `python3 evals/delivery/suite.py verify dash-product-code dash-audit-range`. Both stories must be valid.

An eval run example:

```sh
python3 evals/delivery/suite.py run /var/tmp/maikelsoft-evals/phase-1 --arm buildspec --story dash-product-code --repeat 1 --parallel 1 --model sonnet --max-minutes 60
python3 evals/delivery/suite.py score /var/tmp/maikelsoft-evals/phase-1
```

Run folders stay outside the home folder, because a `CLAUDE.md` there changes the result.

**Warning.** In the ICM test, a model under test removed all containers of the host and stopped test processes. Run evals on a machine without other Docker work.

The raw logs of the speed test are not on this branch. The Agent Mesh login and the personal settings of Claude Code are also not there.
