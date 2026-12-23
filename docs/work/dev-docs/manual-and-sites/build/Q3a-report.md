# Q3a report: the writing side after demo 2 (dev-docs 2.4.0)

Package Q3a fixes the writing side of a doc set after the second demo: `doc-manual`, the page skills, the shared dev-docs rules, and `pagecheck.py`. The inputs are the demo 2 report (19 skill defects) and the round 2 reviews A, B, and C. The target is a score of 8 or more on each criterion, also for children. I did not change a file in `doc-site` or `scaffold.py` (package Q3b). `sync_shared.py` updated the copies in `doc-site`.

Builder: one session, no commit. Date: 2026-12-22.

## Files

| File | Change |
|---|---|
| `plugins/dev-docs/shared/pagecheck_readers.py` | New rules PC-DEADEND, PC-VALUES, PC-COVER. New parts of PC-CHILD, PC-LABELS, PC-IMG, PC-SHOT, and PC-SEARCH (448 lines) |
| `plugins/dev-docs/shared/pagecheck_rules.py` | PC-TERMS skips HTML and MDX tags. `last_validated` and `applies_to` wait in a draft. The proposal is a known label (496 lines) |
| `plugins/dev-docs/shared/pagecheck.py` | The optional column `proposal` of `labels.md`, and the tables Coverage and Synonyms of `task-test.md` |
| `plugins/dev-docs/shared/style-template.md` | `product_runs`, the Design key `design`, `.mdx` in `plan.md`, the column `proposal`, the caption of a mockup |
| `plugins/dev-docs/shared/page-types.md` | Draft fields, `search_terms` with the whole question, the fix of a problem page, the child problem page, the link form |
| `plugins/dev-docs/shared/doc-rules.md` | DR-45 and DR-48 changed, DR-64 with the sentence of the child. New: DR-50, DR-57, DR-65 |
| `plugins/dev-docs/shared/gates.md` | G-plan shows the Dutch labels. The blind symbol test gets a PNG. The jargon test for a child must pass |
| `plugins/dev-docs/skills/doc-manual/SKILL.md` | Steps 3, 4, 5, and 8, the Audit rows 17 to 21, two gotchas |
| `doc-manual/references/task-test.md` | The sections Coverage and Synonyms, and the whole question |
| `doc-manual/references/image-rules.md` | A new `crops.mjs`, the caption "Ontwerp", `product_runs` |
| `doc-manual/references/manual-pages.md`, `set-workflow.md` | Label proposals in step 3, `product_runs`, the value list, the line `Labels:` in the call contract |
| `doc-manual/scripts/diagram_draw.py`, `diagram_layouts.py` | The number circle has an accent outline. The legend icon of a branch has the split dot |
| `plugins/dev-docs/skills/doc-howto/SKILL.md` | The fix has 2 steps or a link. The child form of a problem page |
| `plugins/dev-docs/skills/doc-reference/SKILL.md` | New template "Value list" |
| `plugins/dev-docs/skills/doc-ui-text/SKILL.md` | New section "Label proposals for a doc set" |
| `tests/test_pagecheck_readers.py` | New class `Q3Writing` (12 tests, match and no-match, Dutch and English) |
| `tests/test_pagecheck.py`, `tests/test_pagecheck_rules.py` | The fixture gets Coverage, Synonyms, and the whole questions in `search_terms`. The `applies_to` case uses `status: ready` |
| `tests/test_diagram.py` | New class `VisibleSigns` (2 tests) |

No new file needs a sync entry. The new rules are in the existing `pagecheck_readers.py`, which each SKILL.md with `pagecheck.py` names already.

## The 7 tasks

| Task | What the skill does now | Check |
|---|---|---|
| 1 Labels | Step 3 gives `doc-ui-text` each label with no Dutch source, and writes its proposal in `labels.md` (column `proposal`, one `OPEN-n` row). G-plan shows the proposals. Pages use the Dutch label, else the proposal. A page for a child and a heading never show an English label. An English label on an adult page gets its explanation once. A release needs the Dutch label of the product | PC-LABELS in the plan, page, and release runs |
| 2 Children | A child problem page has no "Oorzaak", "Oplossing", "Controleren", or "Lukt het nog niet?", and no "Dit geldt voor" line. It ends with the sentence that the child says to the parent. The jargon test for a child must pass before G-release, with a new agent after each fix | PC-CHILD (page run, and `verify.md` in the release runs) |
| 3 Dead ends | The fix of a problem page has 2 steps or more, or a step and a link. A missing step is a TODO with `blocked_by`: a warning in the draft, an error before release | PC-DEADEND |
| 4 Search | `search_terms` holds the whole question. A Synonyms table gives the words of the reader, and each search runs again with each synonym. A Coverage table maps each feature of the source to a page or an `OPEN-n` row | PC-SEARCH, PC-COVER |
| 5 Value lists | `doc-reference` has a "Value list" template: one table, the Dutch name in bold, 2 sentences for each value. The site shows a table row as a card (Q2) | PC-VALUES |
| 6 Design images | A mockup names its design file and has the image title "Ontwerp" ("Design"). The site shows the title as the caption. It can ship when `product_runs` is `no`. While the product runs, it blocks the release | PC-IMG |
| 7 Defects | See the next table | - |

## The defects of demo 2

| ID | Side | Result |
|---|---|---|
| S1, S2, S4, S17, S19 | Site | Package Q3b |
| S3 | Site | Package Q3b. Task 1 removes the English labels from a Dutch child page, so A26 gets fewer hits |
| S5 | Writing | `page-types.md`: link to the route with a trailing slash, not to the `.md` file. A gotcha in `SKILL.md` |
| S6 | Writing | `style-template.md`: a path of `plan.md` can end in `.mdx`. The checker already reads `.mdx` |
| S7 | Writing | PC-TERMS skips the attributes of an HTML or MDX tag (`alt` of a Figure). Test added |
| S8 | Writing | PC-SHOT reads the hero image of an `import` line and the `picture` prop, and skips the 404 page. Test added |
| S9 | Writing | `crops.mjs`: `viewport`, `scale` (2 by default), `actions`, an `image` source with `clip`, `CHROMIUM_PATH`, 12 px of space, and exit 1 on an empty crop |
| S10 | Writing | Patch only, see "Refused edits". `style-template.md` now puts a label with an apostrophe in backticks |
| S11 | Writing | A child step without a screen passes in a draft when it has a TODO in a comment and the page has `blocked_by` |
| S12 | Writing | Task 1 |
| S13 | Writing | `gates.md`: the blind symbol test gets a PNG render |
| S14 | Writing | The number circle has a 1.5 px accent outline (DG-COLOR checks accent on surface). The branch icon of the legend has the dot |
| S15 | Writing | `last_validated` and `applies_to` are optional in a draft. The release runs need them. `doc-manual` sets `last_validated` to the date of the G-release answer |
| S16 | Writing | Task 2 |
| S18 | Writing | The Design table of `style-template.md` has the key `design` |

## Decisions

1. **A proposal is not a label.** The concept says that a design file is not a source for a label. A proposal of `doc-ui-text` is also not the label of the product. So the pages use the proposal, but the release still needs the Dutch label in `label_nl`. The owner can end this only when the product shows the labels. This keeps the rule of the concept and removes the English words from the pages.
2. **A child sees no English label.** Review C asks for the place and the colour of a button instead. I chose the Dutch proposal. A sentence with a place and a colour gets long. The jargon test of demo 2 failed on the mix of two languages.
3. **One mark for a mockup: the image title.** The site of Q2 makes the title of an image its caption (`docs-html.mjs`). So "Ontwerp" in the title is visible on the site with no new site code.
4. **`product_runs`, not a softer `screens_from_design`.** The demo had no running app. A new key keeps the old meaning of `screens_from_design` (the owner confirms that the design is the product). With `product_runs: yes`, a mockup still blocks the release, as before. An empty value acts as `yes`.
5. **The whole question is an error, not a warning.** The site search (Pagefind) needs each word. The writer can always add the question to `search_terms`, so the error has a cheap fix. Q2 gives a whole question on the built site only a warning (B16). That stays.
6. **A manual set needs Coverage and Synonyms.** Review B found missing features that no question found. Examples are the rights of a child and a chore that comes back each week. A table that the plan run checks is the only stop that the agent cannot skip. A developer set does not need them.
7. **Rule IDs.** DR-50 (no dead end) and DR-57 (value lists) use free numbers. DR-51 to DR-56 are the developer rules.
8. **No new module.** `pagecheck_readers.py` has 447 lines. A new module needs an entry in the SKILL.md of `doc-site` (Q3b) for the sync.

## Refused edits

The mesh refused `shared/doccheck.py` ("outside the declared intent"). The patch is ready: `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q3a/doccheck-S10.patch`. A bold span that holds a contraction counts as one word (a UI label), so STE-4.2 does not fire on "**I'll do this now**". It also adds a test to `tests/test_doccheck.py`. With the patch, the 64 tests of `test_doccheck.py` pass. Apply it, then run the sync:

```sh
cd /home/maikel/projects/maikelsoft-skills
patch -p1 < /home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q3a/doccheck-S10.patch
python3 scripts/sync_shared.py
```

## Hand-over to Q3b (site side)

- Show the caption "Ontwerp" of a mockup as a badge on the figure. The text comes from the image title.
- Give the first column of a value list (a bold name in a table) the style of a chip on the card.
- The jargon test for a child, PC-DEADEND, and PC-COVER have no site part.

## Proof

```text
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
90 skills checked, 31 updated.
(after the review fixes: 90 skills checked, 8 updated.)
90 skills checked, 0 stale.
$ python3 -m unittest tests.test_pagecheck tests.test_pagecheck_rules tests.test_pagecheck_readers tests.test_diagram
Ran 99 tests ... OK
$ python3 -m unittest discover -s tests
Ran 1063 tests in 61.757s
FAILED (failures=5, errors=23, skipped=28)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
```

The 28 failing tests are not in this package:

- 8 are the Playwright UX tests of ux-design (`test_uxcheck`, `test_ux_batch2`, `test_ux_batch3`): the Chromium of Playwright is not installed.
- 16 are in `test_build_site.py` (`KeyError: 'items'` in `build_site.py`) and 4 in `test_scaffold.py` (for example the draft badge is back). These files are the work of Q3b in the same checkout, which is not done yet.

`crops.mjs` ran with Playwright 1.66.1 (`npm view`, 2026-12-22, in the scratch folder) and `CHROMIUM_PATH=/sbin/chromium`. The script made 4 crops at scale 2, for example a dialog after a click and a clip of a PNG. It gave exit 1 on an empty part. doccheck `--level standard` gives 0 errors and 0 warnings on each changed Markdown file of the package and on this report. `skillcheck.py` gives 0 errors on `doc-manual`, `doc-howto`, `doc-reference`, and `doc-ui-text` (1 warning SK-PORT on `argument-hint`, from phase 1).

## Fresh review

One fresh reviewer agent read the code of the checker and the rules, and gave 9 findings and 3 minor points. Fixed:

- A synonym with a backslash stopped the search check: the synonym is now text, not a pattern (test added).
- The help line of a child page needs a quote and a word for the parent ("ouder", "vraag"), not any quoted word (test added).
- The jargon test for a child uses the verdict of the last row in `verify.md` (test added).
- A hero `import` line gets no false PC-IMG: the tag that uses the image has the caption.
- Three cases no longer pass a check by mistake. They are an empty part of a menu path, an empty `id` in Open decisions, and a page without a `status`.
- The message about the summary box of a child page says "remove it". `style-template.md` gives the order of the optional columns.

Kept: a mockup without a `captured` date gets a warning, as for a screenshot. PC-VALUES also accepts a list in a section, so it finds only a wall of text.

## Open points

1. **`doccheck.py` patch** (S10): apply it in a session with the intent for `shared/`.
2. **No eval run.** The skills are "not tested" against prompts. A third demo run must show the scores. Test prompts: a Dutch household manual with English-only designs, a child problem page, a status page for end users.
3. **Not in this package:** menu groups with 1 page (review B, item 5). Also an index page for the section "Voor kinderen" (review C, N4). This is plan or site work.
4. **Release.** I did not change `plugin.json`, `CHANGELOG.md`, or `edit-log.md`. The CHANGELOG needs a "Migrate" part with these changes:
   - `task-test.md` gets the tables Coverage and Synonyms.
   - `labels.md` gets the column `proposal`, and `style.md` gets `product_runs`.
   - Each mockup on a page gets the title "Ontwerp".
