# Q4 report: doc-manual and doc-site fit together (release 2.4.0)

Builder: Q4 (integration fixes). Inputs: the defects D1 to D16 and the visual review of demo 3 (2.33 in light and dark). Frame: the owner decision of 2026-12-22. `doc-manual` owns the content, `doc-site` owns the site, and one contract file is the interface between them.

## Result

- Each defect D1 to D16 has one contract, stated once, with a test. The interface is the new file `plugins/dev-docs/shared/doc-contract.md`.
- The demo 3b proof: `sitecheck` has 0 errors (demo 3: 37). `sitebrowse` has 0 errors. The pre-release run of `pagecheck` shows only open owner decisions and label proposals.
- The visual bar of 2.5 is **not met**. Four review rounds in demo 3b gave 2.22 to 2.44 for light, and 2.33 to 2.44 for dark. No criterion scored 1. "Open points" gives the causes that remain, with the owner of each.
- No commit, no push, and no change to the git state. I did not call `declare_intent`, `end_intent`, or `start_work`.

## The contract

`doc-contract.md` gives the ownership of each part, the folders, and the status values. It gives the front matter fields, required for a draft and for a ready page. It also gives the page types, the title limit, the link form, and the image names and captions. And it gives the example data and the meta files that the site reads. Its last table names the check of each side for each rule.

| Rule | `doc-manual` side | `doc-site` side | Test on both sides |
|---|---|---|---|
| Front matter table | `page-types.md` has a copy, PC-FM | `content.config.ts` | `Contract` in `tests/test_pagecheck_rules.py` |
| Page types and status values | `pagecheck_rules.TYPES`, PC-FM | The schema, A19, A33 | `Contract` |
| `last_validated` of a draft | PC-FM accepts it in the page run and the pre-release run | The schema accepts it, A18 skips a draft | `BothSides` |
| Titles, 60 characters | PC-TITLE-CODE | A4 counts the page part of the tab title | `BothSides` |
| Links: the relative `.md` path | PC-LINK-FORM | `docs-html.mjs` rewrites it to the route | `BothSides` |
| No example domain in end-user text | PC-EXAMPLE | A30 | `BothSides` |
| Each check of the table exists | `pagecheck` sources | `sitecheck` sources | `BothSides` |

## Defects

| ID | Fix | Where | Test |
|---|---|---|---|
| D1 | "Screens from the design files" gives the spec of `crops.py` (`padding`, `-2x.png`, `theme`, `replace`), not the old Node script | `image-rules.md` | `ImageRulesText` |
| D2 | The G-plan question has sentences of 20 words or fewer | `gates.md` | `Gates` (doccheck on each filled question) |
| D3 | CROP-SCROLL reads the computed overflow first | `crops.py` | `Q4Crops` |
| D4 | PNG-CUT ignores a smooth gradient (a least-squares curve for each edge line) | `pngcheck.py` | `Q4Crops` |
| D6 | `last_validated` is optional in the schema | `content.config.ts` | `SiteSchema`, `Contract` |
| D7 | Link form: the relative `.md` path. New check PC-LINK-FORM. The sample pages use it | `doc-contract.md`, `page-types.md`, `pagecheck_readers.py`, `assets/samples` | `ManualPages`, `DocsHtml`, `BothSides` |
| D8 | PC-LABEL-NEW (warning) lists a bold label without a row. Step 6 gives these labels to `doc-ui-text` | `set-workflow.md`, `SKILL.md`, `pagecheck_readers.py` | `ManualPages` |
| D9 | A18 skips a draft page | `sitecheck_rules.py`, `site-checks.md` | `SiteSchema`, `BothSides` |
| D10 | One limit: 60 characters for the title, A4 counts the page part | `pagecheck_rules.py`, `sitecheck_rules.py` | `ManualPages`, `SiteSchema`, `BothSides` |
| D11 | DG-SPEC refuses a step that is optional and accent | `diagram.py`, `diagram_layouts.py` | `OptionalAccent` |
| D12 | DR-22: no example domain in end-user text. New check PC-EXAMPLE | `doc-rules.md`, `pagecheck_readers.py` | `ManualPages`, `BothSides` |
| D13 | The caption on a page for a child is "Zo ziet het er ongeveer uit". The alt text is for the reader of the page | DR-45 in `doc-rules.md`, PC-IMG | `ChildCaption` |
| D14 | An image under a list step without a blank line also becomes a screen figure | `docs-html.mjs` | `DocsHtml` |
| D15 | The pre-release run accepts a draft without `last_validated` | `pagecheck_rules.py` | `ManualPages`, `BothSides` |
| D16 | The hero keeps its caption | `scaffold_plan.py`, `scaffold_pages.py`, `StartHero.astro` | `StartPage` |

## Visual causes fixed in the assets and image rules

| Cause (demo 3 review) | Fix |
|---|---|
| A wide design crop showed its text at 3 px | CROP-WIDE: a crop is 640 CSS px wide or less |
| English design screens on a Dutch page | The action `replace` of `crops.py` puts in the Dutch labels and sample data |
| One image 3 times on a child page | PC-IMG: a page shows each image once. DR-60: each step gets the crop of its own part |
| An empty band beside each step, two right edges | The screen stands under its step, inside the text column, 26rem wide or less (20rem on a page for a child) |
| A diagram at half its width, with text of 6 px | The diagram pair shows at its natural width (340 px, 680 px from 72rem) |
| Rainbow topic tiles, orphan titles, a coral second accent, a 3-colour hero | One tint for the tiles, balanced titles, 3 columns at 1440 px, one accent, a 2-stop hero (flat in dark) |
| Three arrow styles, "Volgende" aligned in two ways | One Lucide arrow, both cards read from the left |
| The h1 at two heights, a TOC with 1 or 2 entries | Each doc page has a breadcrumb, a TOC needs 3 h2 headings |
| Small text and targets | "In het kort" 15 px, menu and search buttons 44 px, the theme select with a margin |
| Dark screens glare | Brightness 70% in the dark theme, a ring only on the image |

## Decisions

1. The contract is `doc-contract.md` in `plugins/dev-docs/shared/`. The sync copies it into `doc-manual` and `doc-site`, because both SKILL.md files name it. The page skills do not get it. So `page-types.md` keeps a copy of the front matter table for the page writers. A test keeps the copy the same.
2. The link form is the relative `.md` path, because the site serves each page one folder deeper than its file. A relative route breaks, and `docs-html.mjs` already rewrites the `.md` form. PC-LINK-FORM does not check that the file exists: A7 and the links validator of the site do that.
3. PC-LABEL-NEW is a warning with its own ID, because a page also uses bold for a typed value.
4. The reviews of demo 3 reverse two Q3b decisions. The screen stands under its step (Q3b decision 6). Each doc page has a breadcrumb (Q3b decision 10).
5. CROP-WIDE is an error at 640 CSS px. A step crop at its CSS width then fits the text column of 680 px.
6. The tests are in the existing test files. The mesh refused a new test file (outside the declared intent).

## Demo 3b

Folder: /home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/demo3b. Built site: /home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/demo3b/household-site/dist (preview build with the drafts). I served nothing.

What I did, only by the fixed skills:

1. Copied `household-manual`. A sub-agent applied the content rules:
   - The `.md` links.
   - A new `crops.json`: 35 crops, 304 to 402 CSS px wide, with `replace` to Dutch.
   - One crop for each step of the 11 pages for a child, with the child caption.
   - The new G-plan question, and no bold on 2 words that are no labels.
2. Scaffolded a new `household-site` with the fixed `scaffold.py` (manual, nl, warm, accent #7F5BDD, Inter). I copied `node_modules` of demo 3 (the same pins), so no install ran.
3. Copied the pages into `src/content/docs`, and built with `DOCS_SHOW_DRAFTS=1 node node_modules/astro/bin/astro.mjs build`. The brief allows npm only under `scratchpad/build/`.

```text
pagecheck page run (site content): pagecheck: 0 errors, 0 warnings | run=page
pagecheck --release --pre:         pagecheck: 132 errors, 0 warnings | run=pre
    98 PC-LABELS (label proposals), 32 PC-FM applies_to (version is OPEN-3),
    1 PC-APPROVE (G-plan open), 1 PC-CHILD (jargon test for a child, run 3 of demo 3 open)
crops.py:   crops: 0 errors | crops=35 files=35
sitecheck:  sitecheck: 0 errors, 0 warnings | pages=42
sitebrowse: INFO B17 29 of 29 questions show their answer page in the first 5 results
            sitebrowse: 0 errors | pages=41 checks=B1,...,B17   (53 warnings B16)
```

Visual review: a fresh agent for each theme and each round opened all 22 screenshots of its theme. The files are `visual-review*-{light,dark}.md` in the demo 3b folder.

| Round | Light | Dark | Fixes after the round |
|---|---|---|---|
| 1 | 2.22 | 2.44 | Diagram at its natural width, one accent, 2-stop hero, card underline on hover, equal tiles |
| 2 | 2.44 | 2.33 | Screen without an empty band, dimmer dark screens, muted overview arrows |
| 3 | 2.44 | 2.44 | Tiles in 2 columns at 820 px, smaller screens on a child page, space under the hero caption |
| 4 | 2.33 | 2.44 | - |

## Order for the workflow skill

The next builder makes the workflow skill from this order. Each row names the skill that does the step.

| No | Step | Skill |
|---|---|---|
| 1 | Read the repository, select the profile and the languages | workflow |
| 2 | Collect the facts, the labels, and the screens. Ask once, with the label proposals of `doc-ui-text` | `doc-manual` steps 1 to 3 |
| 3 | The plan, the question set, `pagecheck --plan` | `doc-manual` step 4 |
| 4 | Gate G-plan | `doc-manual` step 5 |
| 5 | The site questions, the pins, the tokens, the scaffold dry run | `doc-site` steps 1 to 5 |
| 6 | Gate G-install, then the install | `doc-site` |
| 7 | The images (`crops.py`, `diagram.py` with the site tokens) and the pages. Then the new labels through `doc-ui-text` | `doc-manual` step 6 |
| 8 | doccheck and the page run of `pagecheck` | `doc-manual` step 7 |
| 9 | The reviewers of the text | `doc-manual` step 8 |
| 10 | `scaffold.py --meta-only`, the preview build, `sitecheck`, `sitebrowse`. A finding in the page text goes back to row 8 | `doc-site` step 6 |
| 11 | The visual review, then gate G-design | `doc-site` step 7 |
| 12 | `pagecheck --release --pre` and the Audit, then gate G-release. After yes: `status: ready` and `last_validated`, then `pagecheck --release` | `doc-manual` step 9 |
| 13 | The release build and `sitecheck --release`. The deploy is a step for a person | `doc-site` |
| 14 | One report with the parts of both skills | workflow |

## Commands (repository)

```text
$ python3 scripts/sync_shared.py
90 skills checked, 0 updated.
$ python3 scripts/sync_shared.py --check
90 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 1117 tests in 54.567s
FAILED (failures=1, errors=7, skipped=30)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
```

The 8 failing tests are the Playwright UX tests of the ux-design plugin (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`): Chromium does not start for them. Each other test passes. doccheck shows 0 errors on each Markdown file that I changed. `site-rules.md` keeps its warning STE-3.5 on the heading "Type, spacing, shape" from before.

## Files

- New: `plugins/dev-docs/shared/doc-contract.md` (and its copies in `doc-manual` and `doc-site` from the sync).
- Shared: `gates.md`, `page-types.md`, `doc-rules.md`, `pagecheck_rules.py`, `pagecheck_readers.py`, `crops.py`, `pngcheck.py`.
- `doc-manual`: `SKILL.md`, `references/image-rules.md`, `references/set-workflow.md`, `scripts/diagram.py`, `scripts/diagram_layouts.py`.
- `doc-site`: `SKILL.md`, `references/site-checks.md`, `references/site-rules.md`, `scripts/sitecheck_rules.py`, `scripts/scaffold_plan.py`, `scripts/scaffold_pages.py`, and in `assets/base/src/`: `content.config.ts`, `docs-html.mjs`, `route-data.ts`, `components/StartHero.astro`, `components/Breadcrumb.astro`, `styles/sections.css`, `styles/start.css`, `styles/components.css`, `styles/content.css`. The sample pages in `assets/samples/` use the `.md` links.
- Tests: `test_pagecheck_rules.py` (`Contract`, `BothSides`), `test_pagecheck_readers.py`, `test_pagecheck.py` (fixture links), `test_sitecheck_rules.py`, `test_diagram.py`, `test_build_site.py`.

## Open points

1. **Visual bar.** The causes that the reviewers still name, with their owner:
   - A page for a child has 5 loud design images (DR-60: one for each step). This rule of `doc-manual` works against the Calm rule of `doc-site`. Proposal for the owner: a step for a child gets a crop of only the control that it names, 240 px high or less.
   - The narrow layout of `diagram.py` has tall boxes with much empty space at 390 and 820 px (`doc-manual`).
   - Light design screens on a dark page. `crops.py` can make the dark files (`theme` `both`) when the design has a dark mode (`doc-manual`).
   - A page without a TOC leaves an empty band of 450 px at 1440 px. This is the cost of the same start x on each page (`doc-site`).
2. **Release work.** I did not change `plugin.json`, `CHANGELOG.md`, `README.md`, or the edit log, because another builder works in the same checkout. Proposed changelog lines under 2.4.0: "The contract file `doc-contract.md` is the interface of `doc-manual` and `doc-site`." "New checks PC-LINK-FORM, PC-EXAMPLE, PC-LABEL-NEW, CROP-WIDE." "A link to a page is the relative `.md` path." "A draft builds and passes the site check without `last_validated`."
3. **Crop viewport.** The sub-agent used viewports of 440 to 600 px, not 390 px. At 390 px the phone frame of the design boards overflows.
4. **Content in demo 3b.** 3 steps of pages for a child have no matching design screen. The jargon test for a child is still open from demo 3.
5. **Open overlap.** The page skills read `page-types.md` but not `doc-contract.md`. When the workflow skill comes, give the page skills the contract too (their SKILL.md must name it).
