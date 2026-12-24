# Build report: package P7

This is package P7 of phase 2 ([concept](../concept.md), section 9.1). It has the skill `doc-site` with its README rows, and the eval cases 28 and 29 (with the fixture). It also has the coordinator findings 1 to 6 and the release of dev-docs 2.3.0. Builder: one session, no commit. Date: 2026-12-21.

## Files

New files:

| File | Content |
|---|---|
| `plugins/dev-docs/skills/doc-site/SKILL.md` | The skill: 4 modes, 8 steps, 3 gates, the rules for a run where nobody can answer, commands, gotchas. 12 KB |
| `plugins/dev-docs/skills/doc-site/references/site-rules.md` | The design system from the design file, sections 1-8. Also the visual review with the built-in rubric and the reviewer brief (section 9), and the scaffold tree (section 10) |
| `plugins/dev-docs/skills/doc-site/references/profiles.md` | The 2 profiles, the sidebar sections, the questions of step 2, the pins and the Upgrade steps |
| `plugins/dev-docs/skills/doc-site/references/site-checks.md` | The commands, the inputs, the exit codes, A1-A28, B1-B14, and a table of fixes |
| `evals/dev-docs/fixtures/site-built-faulty/` | A built Dutch site with the 8 planted faults of case 29 (15 files) |

Changed files:

| File | Change |
|---|---|
| `plugins/dev-docs/skills/doc-site/assets/base/src/styles/theme.css` | Finding 1: the main frame paints the sidebar column, so the sidebar colour reaches the footer |
| `.../assets/base/src/styles/components.css`, `.../components/Card.astro` | Finding 2: the underline is on a label span, not on the link, so the arrow has no underline |
| `.../scripts/sitecheck_rules.py`, `tests/test_sitecheck_rules.py` | Finding 3: A5 accepts `alt=""` without a role. The test now expects no finding |
| `.../scripts/scaffold.py`, `scaffold_pages.py`, `assets/pages/start.json`, `tests/test_scaffold.py` | Finding 4: option `--pronoun je|u`, else `pronoun` of `style.md` in `--meta`. The key `nl_u` has the formal texts. The dry run prints the number of packages |
| `.../scripts/sitebrowse.py` | B14 also accepts "Waar begint u?" |
| `docs/work/dev-docs/manual-and-sites/design.md` | Finding 4: section 5 has the Starlight breakpoints (800 px and 1152 px), with the reason |
| `plugins/dev-docs/shared/doc-rules.md` | Finding 5: DR-10 applies to each skill that has the file, also for one page. Fetch live, mark the fact, give URL and date |
| `evals/dev-docs/evals.json` | Case 27 rewritten, cases 28 and 29 new |
| `evals/dev-docs/triggers.json` | Set `doc-site`: 9 start, 9 skip |
| `evals/measure.json` | `site-setup-manual` and `site-check` in the cases of `dev-docs` |
| `plugins/dev-docs/.claude-plugin/plugin.json`, `CHANGELOG.md`, `README.md`, root `README.md`, `docs/work/dev-docs/edit-log.md` | Release 2.3.0 and row E4 |

The sync copied `language.md`, `gates.md`, `style-template.md`, `doccheck.py`, `convert.py`, `mdxstrip.py`, `pagecheck.py`, and `pagecheck_rules.py` into `doc-site`, and `doc-rules.md` into 7 skills.

## Decisions

1. **Description.** I used the text of concept 1.3 without a change. It names "the API reference page". That page comes in phase 3. `profiles.md` says that this version has no Scalar page and no static profile.
2. **Four modes.** The brief adds Visual review to the 3 modes of concept 2.8. G-design runs in that mode only when the SHA-256 of `tokens.css` differs from `tokens_hash` in `verify.md`.
3. **A run where nobody can answer.** The section "When nobody can answer" of `gates.md` is for the pages of `doc-manual`. `gates.md` is outside this package, so `SKILL.md` has its own section and says that it replaces the `gates.md` section. Set up does steps 1-4 and the dry run. It writes only `style.md` and an `open` G-install row.
4. **The reviewer brief and the built-in rubric** are in `site-rules.md` section 9, not in `gates.md`. The design file gives only the names of the 6 `ui-craft` criteria. So I wrote the cells of the built-in rubric.
5. **Check mode changes no file.** Step 6 leaves out B13, because B13 writes screenshots. Step 7 writes the screenshots to a folder outside the repository. It builds with `DOCS_SHOW_DRAFTS=1` and then builds again without it.
6. **Breakpoints.** I kept the Starlight values (P6 decision 6) and changed the design file: other values need copies of Starlight components.
7. **Sidebar (finding 1).** The pane is `position: fixed` and as high as the viewport, so a full-page screenshot cut it. A gradient on `.main-frame` from 800 px paints the same column.
8. **Arrow (finding 2).** `text-decoration: none` on `::after` does not stop the underline of the parent link. The underline moved to `.ds-card__label`.
9. **Fixture of case 29.** `build_site()` of `tests/test_sitecheck.py` writes the clean site, and a scratch script plants the 8 faults. `sitecheck.py` finds all 8. The fixture has no copy of `doccheck.py`, so the skill uses its own copy.
10. **Case 27.** A `tool_ran` check now proves the live fetch from a public docs site. One judge assertion tests the fact marker or the source link. The last assertion says that `doc-howto` and `doc-manual` both pass.
11. **Fixes after the runs and the review.** A fresh reviewer gave 7 blocking findings. They were about the rules of an unattended run, the build order of step 7, and B13 in Check mode. Also about a missing `dist/` and the meaning of "nothing changed". I fixed each one. Case 28 failed J1, because the reply gave only the number of files. Step 5 and step 8 now ask for the whole file list. The Commands block now says that `--source` works only with `--lang both`, because the agent used it with `--lang nl` first.

## Command output

```text
$ python3 evals/trigger.py /var/tmp/maikelsoft-evals/p7-triggers-2026-12-21 --set evals/dev-docs/triggers.json --plugin dev-docs dev-stack ux-design --skill doc-site --runs-per-variant 1 --parallel 2 --model claude-sonnet-5-5
| doc-site | skip | train | 9/9 |
| doc-site | start | train | 9/9 |
| all | all | train | 18/18 |
$ python3 evals/dev-docs/run.py /var/tmp/maikelsoft-evals/p7-cases-2026-12-21 --eval site-setup-manual site-check developer-live-fact --variant plugin --runs-per-variant 1 --parallel 1 --model claude-sonnet-5-5 --budget 1.0 --max-turns 4 --no-grade
developer-live-fact/plugin/1 ok $0.25
site-setup-manual/plugin/1 ok $0.19
site-check/plugin/1 ok $0.10
$ run.py --grade-only, then score.py
developer-live-fact  checks 2/2, judge 3/3
site-setup-manual    checks 3/3, judge 2/3 (J1: the reply gave "51 bestanden", not the list)
site-check           checks 1/1, judge 8/8
$ rerun of site-setup-manual after the fix (p7-cases-rerun-2026-12-21)
site-setup-manual/plugin/1 ok $0.16
site-setup-manual    checks 3/3, judge 3/3
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
90 skills checked, 0 updated.
90 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 908 tests in 49.561s
FAILED (failures=2, errors=7, skipped=27)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed
$ claude plugin validate .
Validation passed
$ sitecheck.py and sitebrowse.py on the rebuilt sample site manual-nl (after findings 1 and 2)
sitecheck: 0 errors, 0 warnings | pages=8
sitebrowse: 0 errors | pages=7 checks=B1,B2,B4,B5,B6,B7,B8,B9,B11,B14
$ skillcheck.py plugins/dev-docs/skills/doc-site
0 errors, 1 warnings (SK-PORT: argument-hint)
```

The trigger queries started these skills. Each start query started `dev-docs:doc-site`. The skip queries started `ux-design:ux-review`, `dev-docs:doc-readme`, `ux-design:web-accessibility`, `dev-stack:aspnetcore-openapi`, `dev-docs:doc-howto`, and `dev-docs:doc-manual`. Three skip queries started no skill. These were "Write the content of the docs.", "Deploy the web app to production.", and "Design the screens of the settings page.".

The 9 failing tests:

- 8 are UX tests (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`). Playwright 1.66.1 does not find `chromium_headless_shell-1260`.
- 1 is `test_measure`. The mesh refused `evals/measure/triggers.json` (patch below).

Cost: triggers USD 1.56, cases USD 0.54, rerun USD 0.16. The run files do not record the grader cost. The total is under the cap of USD 6.

Screenshots after findings 1 and 2: `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/sites/shots-p7/`.

Each Markdown file that I wrote or changed has 0 errors in `doccheck.py --level standard`. Three warnings stay. In `site-rules.md`, the contents line "4 Type, spacing, shape" is the name of a heading. In `profiles.md`, two table cells are lists of folder names.

## Patch for evals/measure/triggers.json (not applied)

The mesh refused the write ("outside the declared intent"). In the set `dev-docs`, replace the end of the `cases` list:

```text
"doc-reference-skip-5"]
```

with:

```text
"doc-reference-skip-5", "doc-site-start-1", "doc-site-start-2", "doc-site-start-3", "doc-site-start-4", "doc-site-start-5", "doc-site-start-6", "doc-site-start-7", "doc-site-start-8", "doc-site-start-9", "doc-site-skip-1", "doc-site-skip-2", "doc-site-skip-3", "doc-site-skip-4", "doc-site-skip-5", "doc-site-skip-6", "doc-site-skip-7", "doc-site-skip-8", "doc-site-skip-9"]
```

Then `test_measure` passes.

## Open points

- **Not the phase eval.** Cases 28 and 29 need 3 runs for each variant, with the baseline. No eval run installs packages, so the eval does not test steps 6 and 7 after G-install. In case 29, `sitebrowse.py` gave exit 3, because the fixture has no `node_modules`.
- **`doc-manual` must name `mdxstrip.py`** (concept 1.5). The file of P3 is outside this package.
- **DR-10 reaches only part of the page skills.** `shared/workflow.md` lets a page skill read `doc-rules.md` only with a call contract or for end users. A single developer page without a doc set gets only the report line. Proposal for step 2 of `shared/workflow.md`: "Fetch each fact about another product live, as DR-10 of `references/doc-rules.md` says."
- **The overlap with `ux-design:web-accessibility`** (concept 1.3): the trigger run sent "Check our docs site for accessibility." to `doc-site`, and "Check the accessibility of the checkout screen." to `ux-design:web-accessibility`. A change to the ux-design description needs its own release.
- **Skip queries without a skill**: "Write the content of the docs." started no `doc-manual`, and "Design the screens of the settings page." started no `ux-design:ux-design`. These are gaps of those skills, not of `doc-site`.
- **Pins.** Starlight 0.43.4 exists, and the pin stays at 0.43.3. The Lighthouse pin is not in `versions.json`.
- **Machine.** Run `python3 -m playwright install chromium` for the UX tests.
