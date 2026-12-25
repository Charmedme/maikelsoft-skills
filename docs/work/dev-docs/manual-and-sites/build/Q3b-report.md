# Q3b report: the site side of the 2.4.0 quality package

Builder: Q3b (site side). Scope: the skill `doc-site`, `scaffold.py`, the assets, `sitecheck`, `sitebrowse`, and the crop helper. Inputs: `demo-report.md` (S1 to S19) and the reviews A, B, and C of demo 2.

## Result

- I ran all checks. Both sample sites have 0 errors.
- The visual review passes the bar of 2.5 with no score of 1. The manual site has 2.56 and the developer site has 2.67.
- The margin target of 2.7 is not reached. Six review rounds with a fresh reviewer each gave 2.33 to 2.67.
- No commit, no push, and no change to the git state. I did not call `declare_intent`, `end_intent`, or `start_work`.

## Items of the brief

| Item | Status | Where |
|---|---|---|
| 1. Screen images: scale 2, next to the step, completeness check, dark frame, zoom | Done | `crops.py`, `pngcheck.py`, check A32, `docs-html.mjs`, `sections.css` |
| 2. Overview pages, breadcrumb links, small groups merged | Done | `[...overview].astro`, `Breadcrumb.astro`, `scaffold_plan.sidebar`, A34 |
| 3. Badge "Concept", release build blocks example.com and OPEN codes | Done | `PageTitle.astro`, A33, `sitecheck.py --release` (A30, A10) |
| 4. Search box opens on click and tap (S2). A search test with whole questions and synonyms | Done | `SearchBox.astro`, B7, B17, `pagefind-ui.mjs`, `search.json` |
| 5. Identity: illustration slot, a colour for each section, shorter hero, no rule above each H2 | Done | `sitetokens.py` (tones), `TopicList.astro`, `start.css`, `theme.css` |
| 6. Reviewer opens each screenshot. A second round under 2.7 | Done | `shots.txt` of B13, `site-rules.md` section 9, SKILL.md step 7 |
| 7. Stacked role table on mobile keeps each cell whole | Done | `docs-html.mjs` (`.ds-cell`) |
| 8. Site defects of the demo | Done: S1, S2, S3, S5, S6, S19. Not site side: S8, S18 (Q3a) | see Decisions |

## Files

New files:

- `plugins/dev-docs/shared/pngcheck.py` and `plugins/dev-docs/shared/crops.py`, with copies in `doc-site/scripts/` made by the sync.
- `doc-site/scripts/scaffold_api.py` and `doc-site/scripts/sitebrowse_search.py`.
- `doc-site/assets/base/src/`: `site-pages.ts`, `components/TaskLinks.astro`, `pages/[...overview].astro`, `styles/sections.css`, `pagefind-ui.mjs`, `search-clean.mjs`, `search.json`.

Changed scripts: `scaffold.py`, `scaffold_plan.py`, `scaffold_pages.py`, `build_site.py`, `sitetokens.py`, `sitecheck.py`, `sitecheck_rules.py`, `sitecheck_nav.py`, `sitebrowse.py`, and `sitebrowse_js.py`.

Changed assets: `SearchBox`, `StartHero`, `Breadcrumb`, `PageTitle`, `Figure`, `TopicList`, `Card`, `content.config.ts`, `nl.json`, `en.json`, `astro.config.mjs.tmpl`, `docs-html.mjs`, `theme.css`, `start.css`, and `components.css`.

Changed text: `doc-site/SKILL.md`, `references/site-rules.md`, `references/site-checks.md`, and `references/profiles.md`.

Tests:

- `tests/test_sitecheck_rules.py`: A26 with a bold label, A33, A34, `--release`, `pngcheck` with synthetic PNG files, and `crops.py`.
- `tests/test_build_site.py`: the nav data, small sections, topics, `search_json`, the tones, `--meta-only`, `docs-html.mjs`, `search-clean.mjs`, and `flatten_small`.
- `tests/test_sitebrowse.py`: B7 click and tap, and B17.
- `tests/test_scaffold.py`: 4 tests changed to the new behaviour.

## Decisions

1. A section with fewer than 3 pages becomes top-level links in the sidebar. A section for a child always stays a group. Without `plan.md`, `scaffold_pages.flatten_small` applies the same rule to the sample folders.
2. An overview page comes from a dynamic route. It is not a content file, so a writer never maintains it.
3. The badge "Concept" is back on a draft page. This reverses decision 5 of Q2: review B asked for it.
4. A30 (example domain) and A10 (an OPEN code) read the whole HTML only with `--release`. In a preview build, the fixtures and the drafts use `docs.example.com`.
5. The cut check of `pngcheck.py` has a limit. It finds content that crosses an edge on two lines. It does not find a box that continues past an edge without text on that edge.
6. The main column of a doc page is 56rem wide. Text keeps the column of the profile: 680 px for a manual, 720 px for developer docs. Only a step list with screen images and the overview page use the wide column. A tall screen stands under its step.
7. Search: `processTerm` drops the question words and replaces a synonym. The synonyms come from the banned column of the Terms table of `style.md`.
8. B16 tests the search words, and B17 tests whole questions and synonyms in the search box.
9. The static profile (`build_site.py`) keeps each group (`min_group=0`) and has no A34.
10. A page on the top level of the sidebar has no breadcrumb.
11. B13 sets the viewport to the page height before a full-page shot, so the fixed sidebar shows whole.
12. S18 was already fixed by Q3a in the style template. Q3a does S8.

## Command output

```text
$ python3 scripts/sync_shared.py
90 skills checked, 0 updated.
$ python3 scripts/sync_shared.py --check
90 skills checked, 0 stale.
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ python3 -m unittest discover -s tests   (AXE_CORE_JS set)
Ran 1086 tests in 155.327s
FAILED (failures=1, errors=7, skipped=23)
$ sitecheck.py manual-nl/dist --profile manual
sitecheck: 0 errors, 26 warnings | pages=34
$ sitecheck.py developer/dist --profile developer
sitecheck: 0 errors, 0 warnings | pages=8
$ sitebrowse.py manual-nl/dist (B1-B12, B14-B17)
-: INFO B17 24 of 25 questions show their answer page in the first 5 results
sitebrowse: 0 errors | pages=33
$ sitebrowse.py developer/dist (B1-B12, B14-B17)
sitebrowse: 0 errors | pages=7
$ sitebrowse.py sites-q2/household/dist --checks B7   (the old search box)
sitebrowse: 4 errors | pages=21 checks=B7
$ sitecheck.py manual-nl/dist --release
sitecheck: 30 errors, 26 warnings | pages=34   (30 x A33: each page is a draft)
```

The 8 failing tests are the Playwright UX tests of the ux-design plugin (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`). Each fails because Chromium does not start (`BrowserType.launch: Executable doesn't exist`). They are not in this package. All tests of this package pass, also the browser tests of `test_sitebrowse.py`.

The 26 warnings of the manual site are PNG-SCALE. The screen images of the demo set have scale 1. The doccheck of the changed Markdown files gives 0 errors.

## Visual review

| Round | Manual | Developer |
|---|---|---|
| 1 | 2.56 | 2.50 |
| 2 | 2.33 | 2.56 |
| 3 | 2.56 | 2.56 |
| 4 | 2.56 | 2.44 |
| 5 | 2.44 | 2.56 |
| 6 (last) | 2.56 | 2.67 |

Each round had a fresh reviewer, who opened all files of `shots.txt` (44 and 32). No round gave a score of 1. The rounds fixed these findings:

- The left edge of the start page and the 404 page.
- The right edge of blocks and text.
- The empty panel of an overview page.
- The 3+1 card grid.
- The step line and the warm hero in dark mode.
- A duplicate section icon.
- The lone topic tile at 390 px.
- The sidebar cut in a full-page shot.

The score stays near 2.5, and the reviewers do not agree on all points: for example, the colour of the topic tiles.

Screenshots: `scratchpad/build/sites-q3/shots6/`. Sample sites: `scratchpad/build/sites-q3/manual-nl/` and `scratchpad/build/sites-q3/developer/`.

## Open points

1. The margin of 2.7 is not reached. These findings come back in each round:
   - Inter shows the capital I like a lowercase l ("lemand"). The fix is `--font atkinson`, but it needs a pin in `assets/versions.json` (npm and a SHA-256). I did not add it.
   - A code block that scrolls has no edge fade.
   - The theme select in the menu at 390 px has no label.
   - The table cards at 390 px have a wide label column.
2. Content of doc-manual (Q3a): English labels and screens in Dutch pages, "het het klusje", and "Taken" as a section of 1 page. The B17 question "Ik ben klaar met mijn klusje. Wat nu?" does not find its page.
3. Q3a must name `crops.py` and `pngcheck.py` in the SKILL.md of doc-manual and replace the inline `crops.mjs` in `image-rules.md`.
4. The 4k light and dark files of the household repository have the wrong names.
5. No eval run for this package.
6. `tests/test_scaffold.py` has 508 lines. It had 505 lines before this package.
