# Q6 report: the workflow and hand-over defects of demo 4 (release 2.4.0)

Builder: Q6. Inputs: the demo 4 report (19 skill defects D1 to D19) and the three round-3 reviews of demo 4 (A, B, and C). Also the workflow report and the Q4 and Q5 reports. The split stays: `doc-manual` owns the content, `doc-site` owns the set-up, `doc-workflow` owns the order, and `doc-contract.md` is the one interface.

Two sub-agents did parts of the work: one for the site part (S1 to S10) and one for `diagram.py`. A third agent reviewed the result. At most 2 agents ran at the same time.

## Result

- Each defect D1 to D19 and each of the 9 review items of the coordinator has one fix with a test. The table "Defects" gives the place of each fix.
- The release files of 2.4.0 are ready: `plugin.json`, the CHANGELOG entry with a migration part, and the dev-docs row of the root `README.md`. Also the plugin `README.md` and row E5 of the edit log.
- No commit, no push, and no change to the git state. I did not call `declare_intent`, `end_intent`, or `start_work`. I did not change the demo 4 folder.

## Defects

| ID | Fix | Where | Test |
|---|---|---|---|
| D1 | A demo or a test runs the plugin from the checkout with `claude --plugin-dir` | `run-steps.md` | `Q6Texts` |
| D2, D3 | The page run checks the start page source (`--start`, default `docs/<set>/index.md`) and skips the `index.mdx` of the site. Row 7 names the source | `pagecheck.py`, contract "Folders", `doc-workflow`, `doc-manual` step 7 | `Q6Pages` |
| D4 | PC-SHOT accepts `<!-- TODO: screen: ... (OPEN-n) -->` with `blocked_by` in the page run. The release runs refuse it | `pagecheck_readers.py`, `image-rules.md`, contract "Images" | `Q6Pages` |
| D5 | The same finding after 2 fixes stops the run, not only the fix loop. The row stays `waiting` | `doc-workflow` | `Q6Texts` |
| D6 | A gap row has no search words. The plan run refuses them (PC-TASKS) | `pagecheck_readers.py`, `task-test.md`, contract | `Q6Plan` |
| D7 | "Batches of 2" in `gates.md`: start 2, wait for both replies, then the next 2. All three skills point to it | `gates.md`, three `SKILL.md` files | `Q6Texts` |
| D8 | The author measures `image_scale` from the file. `replace` on a PNG is bad usage. The new column `lang` of `images.md` blocks an image in another language (PC-IMG) | `crops.py`, `image-rules.md`, `pagecheck.py` | `Q6Crops`, `Q6Pages` |
| D9 | A label with a placeholder matches its filled form. A bare `{name}` matches only itself. Two controls with one English label get two rows | `pagecheck_rules.py`, `pagecheck_readers.py`, `style-template.md` | `Q6Pages` |
| D10 | The dry run and G-install give the number of packages with their dependencies (`install_size` in `versions.json`) | `scaffold.py`, `gates.md` | `InstallSize` |
| D11 | A fixed reviewer set with a design log, and no undo of an earlier fix. The bar is 2.7 with Identity 3. A stalled average sends the next round to the weakest criterion. Section 6a no longer conflicts with TELL-12 | `site-rules.md`, `doc-site` step 7 | `ReviewLoop` |
| D12 | A page for a child gives the design caption once (DR-67) | `pagecheck_readers.py`, `doc-rules.md`, contract | `Q6Pages` |
| D13 | B17 is in the check list of step 6 | `doc-site/SKILL.md` | `B18Whole` |
| D14 | The G-design question has sentences of 20 words or fewer | `gates.md` | `Q6Texts`, `Gates` |
| D15 | A brand font without a pin gets the default font of the design profile, and the report lists it | `doc-site` step 4 | `InstallSize` |
| D16 | Step 2 asks the site URL, else `site_url` = `open`. A release build stops on an example domain in the URL (A30) | `profiles.md`, `style-template.md`, `sitecheck_rules.py` | `ReleaseBlocks` |
| D17 | One dark rule for screen images, and the design-round fixes of demo 4 in the scaffold | `assets/base/src/styles` | `DarkRuleAndPorts` |
| D18 | A `lanes` diagram with 2 or 3 roles and one branch fits both variants | `diagram_layouts.py`, `image-rules.md` | `LanesWithBranch` |
| D19 | New check B18: a screen image shows whole at 390, 820, and 1440 px. The demo 4 cut came from a zoom sign over the image corner | `sitebrowse.py`, `sitebrowse_js.py`, `site-checks.md` | `B18Whole` |

## Review items of the coordinator

| Item | Fix | Test |
|---|---|---|
| 1. Images | Crops at scale 2 with a 2x `srcset` and a 12 px margin. CROP-NARROW under 420 CSS px or the phone width. B18, the space before the load, and `lang` of `images.md` | `Q6Crops`, `ScreenSize`, `B18Whole`, `Q6Pages` |
| 2. Dark mode | One rule with `--ds-shot-filter` | `DarkRuleAndPorts` |
| 3. Draft marking | One bar for the whole site in a preview build. A release shows no mark | `DraftBar` |
| 4. Sidebar | Each section is a group. PC-PLAN-SECTION refuses a section name with a banned word | `SidebarGroups`, `Q6Plan` |
| 5. Review loop | See D11. The narrow diagram has one row for each step at full width | `ReviewLoop`, `NarrowFullWidth` |
| 6. Release blocks | A30 on the site URL, `robots.txt`, and the sitemap. A10 on the placeholder of a missing screen | `ReleaseBlocks` |
| 7. Children | A picture on each card of a child overview, and targets of 44 px | `ChildFaces` |
| 8. Search | B17 needs the top 3 and types the Synonyms table. Old words go into Synonyms. PC-COVER fails when a feature leaves the Coverage table of the last commit | `SearchRank`, `Q6Plan` |
| 9. Repetition | The summary box only for a need before the start (PC-SUMMARY warning). A value list says a repeated value once. PC-PROCESS-IMG | `Q6Pages`, `Q6Texts` |

Contact data: PC-CONTACT gives an error for an e-mail address or a phone number on a page without a G-contact yes. G-contact is part of G-plan (`gates.md`, DR-66, contract "Contact data").

## Decisions

1. **The start page order stays.** Row 6 still writes a first `index.mdx`, because the build needs a start page. The fix is in the hand-over: the page run checks the source, and row 10 writes `index.mdx` again. A change of the row order costs a second scaffold call.
2. **G-contact is a gate of its own, asked in the G-plan message.** One row for each address lets the owner say no to one address. The check cannot tell a person from a team, so each address needs the row.
3. **The child caption once is a warning.** The first design image of a child page still needs the caption (error). A repeated caption is noise, not a risk.
4. **PC-PROCESS-IMG checks the source language only.** A translated page follows its source.
5. **Text tests for skill text.** Where a fix is only text (D1, D5, D7), the test checks the sentence. No eval case tests the behaviour.
6. **The tests are in existing test files.** The mesh refused `tests/test_doc_q6.py` and `tests/test_site_q6.py` (outside the declared intent).
7. **The CHANGELOG has one entry for 2.4.0 with a migration part** under Changed, as "Migrate from 2.3.0". The phase 3 lines come from the P8 to P10 and Q1 to Q5 reports.

## Commands

```text
$ python3 scripts/sync_shared.py
91 skills checked, 26 updated.
$ python3 scripts/sync_shared.py --check
91 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 1175 tests in 62.921s
FAILED (failures=1, errors=7, skipped=30)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ wc -c plugins/dev-docs/skills/doc-site/SKILL.md
19822
```

The 8 failing tests are the Playwright tests of ux-design (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck.MockupTests`). Chromium does not start for them. doccheck shows 0 errors on each Markdown file that I changed. The site agent ran the warm and calm sample sites: `sitecheck` 0 errors and `sitebrowse` 0 errors with B18. B18 found 26 errors on the demo 4 build, with the cut step image.

## Open points

1. **No demo after Q6.** A demo 5 must show the effect on the visual score and on the reviews.
2. **`lang` is optional in `images.md`.** A screen row without `lang` gives no warning yet, so an old set passes.
3. **The static profile** has no placeholder, no draft bar, and no search weights yet.
4. **2.2.0 and 2.3.0 have no tag.** The CHANGELOG link of 2.4.0 compares with `dev-docs-v2.1.0`. The coordinator decides if the entries of 2.2.0, 2.3.0, and 2.4.0 become one release.
5. **PC-PLAN-SECTION matches whole words.** "Taken" fails only when `banned` has "taken". Write each form of a word in `banned`.
6. **`doc-site/SKILL.md` has 19,822 of 20,000 bytes.** The next change must move text to a reference file.
7. **PC-COVER needs a commit.** In a folder without git, or before the first commit, it cannot see a dropped feature.
