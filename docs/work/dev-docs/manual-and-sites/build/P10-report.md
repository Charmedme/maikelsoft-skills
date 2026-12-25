# P10 report: the static profile of doc-site (dev-docs 2.4.0, phase 3)

Package P10 of [the concept](../concept.md), section 9.1: `build_site.py` and `site_theme.py` for a project that allows no Node toolchain. Builder: one session, no commit. Date: 2026-12-22.

**Result in one line.** The static build of the sample manual passes `sitecheck.py` and `sitebrowse.py` with 0 errors. A fresh reviewer gives 2.78 in round 3, with no score of 1.

## Files

New files:

| File | Lines | Content |
|---|---|---|
| `doc-site/scripts/build_site.py` | 361 | The command line and the set reader. The sidebar from `plan.md`, and previous and next for each reader. The assets, the search index, the sitemap, `nav.json`, and `sitecheck.json`. The tokens, the fonts, and `--samples` |
| `doc-site/scripts/site_theme.py` | 336 | The CSS on the tokens of `sitetokens.py`, the font faces, print styles, and the script (theme select, menu, search dialog, copy button, current TOC item) |
| `doc-site/scripts/site_markdown.py` | 388 | The Markdown of `doc-manual`: callouts, the summary box, steps, tables, and HTML blocks. Code with a title bar and the code theme. The picture pair of `diagram.py` |
| `doc-site/scripts/site_html.py` | 219 | The page shell, the doc page, the start page from `index.md`, the 404 page, and the Dutch and English UI strings |
| `doc-site/scripts/site_search.py` | 173 | The search index and `pagefind/pagefind.js`, with a light Dutch stemmer |
| `tests/test_build_site.py` | 290 | 26 tests |
| `evals/dev-docs/fixtures/planbord-static/` | 12 files | The sample manual with a `diagram.py` pair and a README with the rule "no Node" |

Changed files:

| File | Change |
|---|---|
| `doc-site/SKILL.md` | `build_site.py` in `allowed-tools`, the intro, step 5, the commands, and the list of the helper modules |
| `doc-site/references/profiles.md` | New section "The static profile (no Node)": when to choose it, a table of the differences, the fonts |
| `doc-site/scripts/sitecheck_nav.py` | A29 ends the sidebar block at the first `</nav>` or `</sl-sidebar-state-persist>` (2 lines). Starlight output gives the same result |
| `evals/dev-docs/evals.json` | Case 31 `site-static-no-node` (18 lines at the end) |
| `evals/measure.json` | The case name `site-static-no-node` in the case list of dev-docs, because `test_measure` compares it with `evals.json` |

## Decisions

1. **A stdlib search index, not Pagefind.** The coordinator chose this. The concept says "Pagefind indexes the output through its Python package". The index writes `pagefind/pagefind-entry.json` and `pagefind/pagefind.js`. The script has the part of the Pagefind API that the site and `sitebrowse.py` use: `init`, `search`, `data()`. So A15, B7, and B16 run without a change. The entry file says `"version": "build_site static index 1"`, so a person can see that it is not Pagefind.
2. **Dutch-aware matching.** Accents fold (één = een). A light stemmer removes diminutives and the endings -en, -e, -s, and -heden. Then it makes double letters single: kolommen = kolom, statussen = status, maak = maken. Stop words leave the query. A part of a compound word matches at half weight (doel finds sprintdoel). Each word of the query must match, as in Pagefind. Python and the script share the rule data: `module_js()` puts the Python lists into the script. I removed a rule for the ending -t, because "sprint" and "sprinten" then got two stems.
3. **`build_site.py` writes `nav.json`, not `scaffold.py`.** The concept says that the scaffold writes it. The static profile has no scaffold step, because it installs no package. So each build reads `plan.md` with `scaffold_plan.sidebar`, as Q2 does for Starlight. It writes `nav.json` as a record.
4. **One change in a checker.** A29 read the sidebar until `</sl-sidebar-state-persist>`, an element of Starlight only. Without it, A29 read the links of the whole page. The edit ends the block at the first `</nav>` too. The tests of `test_sitecheck` and `test_sitebrowse` pass.
5. **One language.** The concept limits the static profile to one language. `--lang nl|en` sets the UI strings and the `lang` attribute. The site has no language switch.
6. **Fonts without npm.** `--fonts DIR` takes the 4 woff2 files, checks the SHA-256 of `versions.json`, and copies them to `dist/assets/fonts/`. Without `--fonts`, the site shows the fallback face, and the build gives a note.
7. **The tokens are the tokens of the Starlight profiles.** `sitetokens.tokens_css` writes `tokens.css` with the `--sl-` aliases. So A28 runs, and the G-design hash works the same. For a browser without JavaScript, the CSS adds the light roles under `prefers-color-scheme: light`.
8. **Draft pages.** The build leaves out a page with `status: draft`, as the release build of Starlight does. `--drafts` replaces `DOCS_SHOW_DRAFTS=1`. The start page is always built.
9. **`--samples`.** It writes the filled sample set to `sample-set/` of `--out`, so that `sitecheck.py` finds `plan.md` and the pages.
10. **A `dist/` of another tool needs `--force`.** The build writes the marker file `dist/.build_site` and replaces only its own `dist/`.
11. **The developer profile** gets its tokens and type sizes, and the start page of the manual form. It has no API reference page, because Scalar needs Node.

## Proof

The proof set is the sample manual of `assets/samples/manual/nl` with one more image. That image is a `diagram.py` pair on the reference page, made from the `tokens.json` of the build. The source is in `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/static-proof/`, and the site is in `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/static/`.

~~~text
$ python3 build_site.py --pages static-proof/pages --meta static-proof/meta --drafts --product Planbord --out static --fonts .../@fontsource-variable
build_site: 7 pages, 5 sidebar groups, search index of 7 pages | .../static/dist
$ python3 sitecheck.py dist --profile manual --source static-proof/pages --tokens tokens.css
sitecheck: 0 errors, 0 warnings | pages=8
$ python3 sitebrowse.py dist --profile manual --axe .../axe.min.js --checks B1,...,B12,B14,B15,B16
sitebrowse: 0 errors | pages=7 checks=B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11,B12,B14,B15,B16
$ python3 sitebrowse.py dist --profile manual --checks B13 --out static/shots-r3
-: INFO B13 32 screenshots in .../static/shots-r3
~~~

`sitebrowse.py` used the system Chromium, because the Chromium build of Playwright 1.66 is not on this computer. A search probe in the browser gave these first results. "projecten" and "kolommen aanpassen" give the page "Een project instellen". "sprintdoel" and "doel" give the sprint page. "zzqxjw" gives no result.

### Visual review (fresh reviewers, ux-design:ui-craft, bar 2.5, no 1)

Each round had a new reviewer with only the 32 screenshots, `site-rules.md`, and the stock Starlight screenshots of P6.

| Round | Average | Score of 1 | Fixes after the round |
|---|---|---|---|
| 1 | 2.56 | none | Table columns and topics grid. Pager and a plain TOC bar. Step circles and softer dark callouts. Flat hero and card links. Theme select, menu label, and the 404 card |
| 2 | 2.56 | none | The 404 page on the doc grid. A step line to the next circle. Pager side by side from 800 px. The lead in `text` and a visible theme label. An ellipsis for the site name, and the first TOC item marked |
| 3 | 2.78 | none | None |

In round 3, Alignment and Content fit score 2. The other 7 criteria score 3.

## Done checks

~~~text
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
90 skills checked, 0 updated.
90 skills checked, 0 stale.
$ python3 -m unittest tests.test_build_site
Ran 26 tests ... OK
$ python3 -m unittest discover -s tests
Ran 1035 tests in 56.765s
FAILED (failures=1, errors=7, skipped=28)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
~~~

The 8 failing tests are the Playwright tests of ux-design (`test_uxcheck`, `test_ux_batch2`, `test_ux_batch3`). Chromium of Playwright does not start, as in P8, P9, and Q2. doccheck `--level standard` gives 0 errors on 4 files. These are `SKILL.md`, `profiles.md`, the fixture README, and this report. The 2 warnings of `profiles.md` are folder lists of the earlier text. `skillcheck.py` gives 0 errors and 1 warning: SK-PORT on `argument-hint`, from phase 1.

## Open points

1. **Round 3 findings, not fixed.**
   - A diagram of `diagram.py` has an inner inset of 16 px.
   - The start page column starts at x=348, a doc page at x=376.
   - The topic tiles make a grid of 3 and 2.
   - The site name is cut at 390 px when the menu is open.
2. **Content findings for `doc-manual`** (sample pages): the caption repeats a legend line, and a lead of 4 lines. Also the order of the "Sprints" group in the sample `plan.md`.
3. **No eval run** of case 31. The release of phase 3 adds the edit-log row and the CHANGELOG entry. It also sets the version and the README row.
4. **A `.mdx` page** does not render its components in the static profile. `profiles.md` says so.
5. **No walkthrough.** No fresh agent did the tasks at 390 px for this package.
6. **Pagefind file names.** If a later version gets a real Pagefind run without Node, `build_site.py` can call it instead of `site_search.py`. The checks do not change.
