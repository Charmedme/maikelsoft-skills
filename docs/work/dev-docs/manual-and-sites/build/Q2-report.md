# Q2 report: the site side after the demo (dev-docs 2.4.0, phase 3)

Package Q2 fixes the site side of a doc set: the skill `doc-site`, `scaffold.py`, the assets, `sitecheck.py`, and `sitebrowse.py`. The inputs are the demo report (22 defects) and the reviews A, B, and C of the demo. Also the P8, P9, and Q1 reports. I did not change a file of `doc-manual`, the page skills, the shared rules, or `pagecheck`. Builder: one session, no commit. Date: 2026-12-22.

**Result in one line.** The developer site and the sample manual pass the visual bar (2.78 and 2.78). The household site with the warm profile stays at 2.44 after 3 design rounds, so its G-design stays closed. The Scalar page stays at 2.00.

## Files

New files:

| File | Content |
|---|---|
| `doc-site/scripts/scaffold_plan.py` | The sidebar, the screenshot templates, and the start page data from `plan.md` and `index.md` (215 lines) |
| `doc-site/scripts/sitecheck_nav.py` | Check A29 (the sidebar follows `plan.md`), and the searches of `task-test.md` for B16 (122 lines) |
| `doc-site/scripts/sitebrowse_js.py` | The JavaScript of `sitebrowse.py`, and the new snippets of B13, B15, and B16 (110 lines) |
| `doc-site/assets/base/src/docs-html.mjs` | An Astro integration that rewrites the built HTML: no HTML comment, table boxes, screen figures, first image eager |
| `doc-site/assets/base/src/styles/start.css` | The start page: hero, audience cards, all topics, help line |
| `doc-site/assets/base/src/components/TopicList.astro`, `HelpLine.astro` | "Alle onderwerpen" and the help line of the start page |
| `doc-site/assets/samples/manual/{nl,en}/_meta/plan.md`, `index.md` | The sample set gets a plan and a start page |

Changed files:

| File | Change |
|---|---|
| `doc-site/scripts/scaffold.py` | Sidebar and start page from the set, `--design calm|warm`, `--pages`. No default version, owner, or error link. `nav.json`, the keys `plan`, `task_test`, and `templates` in `sitecheck.json`. Copies `pagecheck_readers.py`, `sitecheck_nav.py`, and `sitebrowse_js.py` (495 lines) |
| `doc-site/scripts/scaffold_pages.py` | The new manual start page (no splash), neutral texts, the lead of the developer samples |
| `doc-site/scripts/sitetokens.py` | The warm design: cream surfaces, `accent-2`, `sun`, larger radii, `--ds-text-child`, and their contrast checks |
| `doc-site/scripts/sitecheck.py`, `sitecheck_rules.py` | A10 reads HTML comments and `OPEN-n`. New A29, A30 (example domains), A31 (a tab title that repeats a part). `--plan` |
| `doc-site/scripts/sitebrowse.py` | B6 runs on each template. B13 loads the images and adds the open menu. New: B15 (tables at 390 px) and B16 (search terms and task questions). The template set of `site-rules.md`, `--task-test` (487 lines) |
| `doc-site/assets/base/` | `route-data.ts`: pagination for each reader, planned links, one tab title. `content.config.ts`: `reader` and `search_terms`. `Footer`: zoom dialog, real values only. `Figure`: light and dark pair, wide file, screen. Also `Head`, `PageTitle`, `Breadcrumb`, `StartHero`, `Card`, `Illustration`, `icons.ts`, the i18n strings, the CSS files, and `astro.config.mjs.tmpl` |
| `doc-site/assets/openapi/ApiReference.astro` | The owner falls back to the product, because `--owner` is optional now |
| `doc-site/assets/pages/start.json`, the sample `start.json` files, the sample pages | Neutral texts, "Wat wil je doen?", `search_terms` |
| `doc-site/SKILL.md` | `npm view` for the pins, the design profile, `--meta` for the navigation, the design rounds, the walkthrough, the gate, the copied checkers, three gotchas |
| `doc-site/references/site-rules.md`, `site-checks.md`, `profiles.md` | The rules of this report |
| `docs/work/dev-docs/manual-and-sites/design.md` | New section 12 with the changes and their reasons |
| `tests/test_scaffold.py` | Class `SetTests` (6 tests), the new files in the file list, the new start heading |
| `tests/test_sitecheck.py` | The A17 test of the P8 report. Tests for A10, A30, and A31. Class `SidebarOrder` (6 tests) for A29 and the searches. A fixture link without `example.com` |
| `tests/test_sitebrowse.py` | B15 browser test, class `Templates`, the new screenshot count |

## Decisions

1. **No rehype plugin.** Astro 7 renders Markdown with Sätteri. `markdown.rehypePlugins` then needs `@astrojs/markdown-remark`, a new package. So I chose an Astro integration that rewrites `dist/` after the build. It works with each Markdown processor and needs no pin.
2. **Sidebar items are links, not slugs.** A slug item stops the build when the page does not exist yet. `route-data.ts` removes a planned link without a page, so the first build after the scaffold works (defect 4).
3. **Groups for each reader.** Q1 gives children their own section ("Voor kinderen"). The sidebar keeps the sections of `plan.md`, and `nav.json` marks the child groups. Previous and next stay inside one reader. Adults move across their own groups, because that is the journey of a parent.
4. **Start page.** A doc page with the sidebar and the menu, not a splash page (review A, B6). The cards come from `index.md`. The 8 to 12 tasks are the links of the cards together. The scaffold gives a note outside that range. The task path shows on the start page only with sample steps. Reviews B and C found a stepper that steps nothing.
5. **No draft badge.** A release build has no draft page, and the reviewers saw the badge as noise. The check date shows only on a page with `status: ready`. The owner moved to the About page.
6. **`--product` has no default.** Without it, the scaffold takes the product from the title of `index.md`. "Planbord" is now only the product of the samples.
7. **Option name `--design`.** `--style` is the path of `style.md` in `sitecheck.py` (defect 22), so the design profile has its own name.
8. **B16 severity.** Pagefind finds a page only when it has each word. A search word of `task-test.md` or `search_terms` with no hit is an error. A whole question with no hit is a warning, because few readers type a whole question.
9. **Pagefind and the search terms.** `PageTitle` puts `search_terms` in a hidden element in the page body. Pagefind indexes it, as a probe showed ("beginnen" finds the page with that term only).
10. **Template count (defect 15).** 5 templates. A page for a child and the API page add a template when the site has them. The open menu at 390 px adds 2 images.

## Proof

The sites are in `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/sites-q2/`: `manual-nl` (sample, calm), `developer` (sample with the Scalar page), and `household` (the demo pages, warm). For `household`, a prep script (`../q2-prep.py`) made the set in the form of Q1. It removed the body H1 and moved the child pages to "Voor kinderen". It wrote two child pages and added `search_terms`. It used the P9 diagram pairs, and the design mockups of the Household repository as screens. The node modules are a link to the P8 site, with the same pins.

```text
== manual-nl
sitecheck: 0 errors, 0 warnings | pages=8
sitebrowse: 0 errors | pages=7 checks=B1,...,B12,B14,B15,B16
== household
sitecheck: 0 errors, 0 warnings | pages=22
sitebrowse: 0 errors | pages=21 (5 B16 warnings: whole questions)
== developer
sitecheck: 0 errors, 0 warnings | pages=9
sitebrowse: 0 errors | pages=8
```

Before the content fix, the household set gave 8 A30 errors for `support@example.com` (`household-sitecheck-before-content-fix.log`). The old demo site gives A10, A29, A30, and A31 errors with the new checks.

Screenshots: `sites-q2/shots/<site>/`, 32 to 38 images for each site.

### Visual review (fresh reviewers, ux-design:ui-craft, bar 2.5, no 1)

| Site | Round 1 | Round 2 | Round 3 | Score of 1 |
|---|---|---|---|---|
| household (warm) | 2.44 | 2.44 | 2.44 | none |
| developer, 5 templates | 2.78 | - | - | none |
| developer, Scalar page only | 2.00 | - | - | none |
| manual-nl (calm sample) | - | - | 2.78 | none |

The fixes between the rounds:

- Images load before a full-page shot.
- The hero screen is whole and upright. The start page has one search box.
- Compact table cards, and topic tiles with a border and a page count.
- Stronger sidebar group labels. No empty TOC rail and no empty mobile bar.

**Design bar not met for the household site.** The open findings of round 3 are partly content and partly site:

- Content (for `doc-manual`): English labels and the crop of the design mockups. Also a mockup above the steps of a how-to, and the narrow boxes of the vertical diagram (P9).
- Site: the start page column starts at x=348 and a doc page at x=376. The audience cards have unequal height. The theme select in the menu is small. These are open for the next round.

After round 3, I made two more fixes (no word break inside a cell, a flat dark hero for both profiles). No reviewer saw them.

### Walkthrough (fresh agent, 390 px, household)

5 of 6 tasks pass with 1 click each from the start page. Task 6 ("Ik krijg geen punten") is partial: the child page answers another problem. Previous and next stayed on the child pages, and the menu was on each page. The gaps are content: the child troubleshooting page is not in the child form, and "kamer rommelig" finds no page.

## Scalar (task 7)

I made no change to the Scalar theme. P8 did 3 rounds (2.0 to 2.33), and the reviewer of this round gives 2.00. The findings are parts of Scalar: two titles, its own column width, nested boxes, the "Show More" button, the order of the blocks at 390 px. A fix needs CSS on internal class names of Scalar, which can change with each version. The limit is in the P8 report and this report. The fallback is `starlight-openapi` (profiles.md).

## Done checks

```text
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
90 skills checked, 0 updated.
90 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 1009 tests in 74.558s
FAILED (failures=1, errors=7, skipped=28)
$ AXE_CORE_JS=.../axe.min.js python3 -m unittest tests.test_sitebrowse
Ran 9 tests ... OK
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
```

The 8 failing tests are the Playwright UX tests of ux-design (`test_uxcheck`, `test_ux_batch2`, `test_ux_batch3`): Chromium of Playwright does not start, as in P8 and P9. The tests of this package pass. doccheck `--level standard` gives 0 errors on `SKILL.md`, `site-rules.md`, `site-checks.md`, `profiles.md`, `design.md`, and this report. The warnings that stay are lists of folder names and the contents line "4 Type, spacing, shape". `skillcheck.py` gives 0 errors and 1 warning (SK-PORT on `argument-hint`, from phase 1).

## Open points

1. **No own test file for the new modules.** The mesh refused `tests/test_sitecheck_nav.py`. Its tests are in `test_sitecheck.py` (class `SidebarOrder`) and `test_sitebrowse.py` (class `Templates`). Move them when the intent allows a new test file.
2. **Household bar.** A 4th design round for the start column offset and the card height. The content findings go to `doc-manual`.
3. **Scalar** stays under the bar (section "Scalar").
4. **Release.** I did not change `plugin.json`, `CHANGELOG.md`, the README rows, or `edit-log.md`. The CHANGELOG needs "Migrate from 2.3": run `scaffold.py --meta --force`, remove the moved `index.md`, and give `--version`, `--owner`, and `--report-url` only with real values.
5. **No eval run** for the new steps (design rounds, walkthrough).
6. **The B6 test** of the fixture site checks one template. The scaffold sites check each template.
