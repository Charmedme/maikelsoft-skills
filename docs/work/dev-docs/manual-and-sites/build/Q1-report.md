# Q1 report: the writing side after the demo (dev-docs 2.4.0, phase 3)

Package Q1 fixes the writing side of a doc set: `doc-manual`, the page skills, the shared rules, and `pagecheck.py`. The inputs are the demo report (22 skill defects) and the reviews A, B, and C of the demo result. The site side is package Q2. I did not change a file in `plugins/dev-docs/skills/doc-site/` or `scaffold.py`. `sync_shared.py` updated the copies in `doc-site`.

## Files

| File | Change |
|---|---|
| `plugins/dev-docs/shared/pagecheck_readers.py` | New (319 lines). New rules: PC-H1, PC-CHILD, PC-READER, PC-SHOT, PC-CODE-NAME, PC-NA, PC-TASKS, PC-SEARCH, PC-PLAN-READER. New parts of PC-FM, PC-LEAK, PC-LABELS, and PC-IMG |
| `plugins/dev-docs/shared/pagecheck.py` | Optional columns at the end of a meta table, the table of `task-test.md`, the import of the new module, PC-SETUP. PC-CODE and PC-QS moved here from `pagecheck_rules.py` (426 lines) |
| `plugins/dev-docs/shared/pagecheck_rules.py` | Optional summary box and headings. The headings of a page for a child. No "not applicable" status. PC-TERMS without the false positives. Open labels (492 lines) |
| `plugins/dev-docs/shared/page-types.md` | Quote rule, `reader`, `search_terms`, no body H1, lighter how-to and tutorial, "Pages for a child", "Call contract" with version 2 |
| `plugins/dev-docs/shared/doc-rules.md` | DR-7 (tables, alt text), DR-13 (TODO in a comment), DR-42, the new DR-45 to DR-49, and the section "Children" (DR-60 to DR-64) |
| `plugins/dev-docs/shared/style-template.md` | `screens_from_design`, the `reader` column of `plan.md`, `source` and `status` in `labels.md`, the kinds `mockup` and `illustration` and the `captured` column in `images.md` |
| `plugins/dev-docs/shared/gates.md` | Jargon test in batches of 8 pages, with a verdict for each page. A jargon test for children. The proxy searches first and stops after 2 runs |
| `plugins/dev-docs/skills/doc-manual/SKILL.md` | Inputs, steps 3, 4, and 6, the Audit rows 3, 16 to 19, and R2, two gotchas |
| `doc-manual/references/manual-pages.md` | New section "Readers", the start page with a hero image and tasks for each audience, roles table without "not applicable", labels with a source |
| `doc-manual/references/task-test.md` | The question set in step 4, with kinds, 5 problem questions for each audience, and search words. The machine format. The proxy stops after run 2 |
| `doc-manual/references/image-rules.md` | Pages that need a screen image, screens from the design files (Playwright script), light, dark, and current images, the kinds `mockup` and `illustration` |
| `doc-manual/references/set-workflow.md` | Fewer OPEN rows, readers in step 3, the question set in step 4, call contract version 2 with `Reader`, `Search terms`, and `Images` |
| `doc-howto`, `doc-tutorial`, `doc-reference`, `doc-explanation`, `doc-changelog` `SKILL.md` | No body H1 with a contract, TODO in a comment, the line `Contract: <n>`. `doc-howto` gets the child form. `doc-tutorial` has no "Clean up" and no numbered step group for end users |
| `plugins/dev-docs/skills/update-docs/SKILL.md` | Names `pagecheck_readers.py`, so that the sync copies it |
| `evals/dev-docs/fixtures/mergeguard-dev/docs/developer/index.md`, `quickstart.md` | The "good" fixture: quoted description, no body H1 |

## Not applied: the test files

The mesh refused each write in `tests/` ("This path is outside the declared intent"). The tests are ready in the scratch folder. They pass there against the code in the repository:

- `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q1/tests/test_pagecheck_readers.py`: new, 14 tests, match and no-match in Dutch and English for each new rule.
- `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q1/test_pagecheck.patch`: the fixture of `tests/test_pagecheck.py` gets `search_terms`, the columns `source` and `status` in `labels.md`, a question set in `task-test.md`, and a TODO in a comment.

Apply them after the intent covers `tests/`:

```sh
cd /home/maikel/projects/maikelsoft-skills
patch tests/test_pagecheck.py < /home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q1/test_pagecheck.patch
cp /home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/q1/tests/test_pagecheck_readers.py tests/
python3 -m unittest tests.test_pagecheck tests.test_pagecheck_rules tests.test_pagecheck_readers
```

Until then, 19 tests of `test_pagecheck.py` and `test_pagecheck_rules.py` fail in the repository, because their old fixture breaks the new rules.

## Patch for Q2 (doc-site, not changed by me)

`doc-site` copies the checker into each site. Without `pagecheck_readers.py`, its `pagecheck.py` gives a PC-SETUP warning in the page run, and a PC-SETUP error in a release run. Q2 must do these three changes:

1. `doc-site/SKILL.md` line 80: add `pagecheck_readers.py` to the list of copied checkers, so that the sync copies it.
2. `doc-site/scripts/scaffold.py` line 55: add `"pagecheck_readers.py"` to `CHECKERS`. Add it to the expected list in `tests/test_scaffold.py` (line 79).
3. The site side of Q1:
   - Put `search_terms` in the search index (Pagefind `data-pagefind-meta`).
   - Give the pages with `reader: child` their own sidebar group.
   - Remove the HTML comments from `dist/`.
   - Give a screen image a 1 px border in `muted` on a dark page.
   - Stop the removal of a body H1, because the pages have none now.

## Decisions

1. **One more checker module.** `pagecheck_rules.py` had 496 lines. The new rules are in `pagecheck_readers.py`. To keep `pagecheck_rules.py` under 500 lines, PC-CODE and PC-QS moved to `pagecheck.py`.
2. **A soft import.** `pagecheck.py` runs without `pagecheck_readers.py`, with the finding PC-SETUP. It is a warning in the page and plan runs, and an error in the release runs. The reason: `doc-site` copies the checker, and I cannot change `doc-site` now. A hard import breaks each site checker until Q2.
3. **Optional columns.** A column name with `?` in `TABLES` is optional at the end of a table. So `plan.md` (`reader`), `labels.md` (`source`, `status`), and `images.md` (`captured`) of phase 1 and 2 stay valid. A release run needs `source` and `status` in `labels.md`, because an unconfirmed label must block the release.
4. **The reader setting.** `reader: adult | child` in the front matter and in `plan.md`, not a new `audience` value. `audience` already selects the rule set (`end-user` or `developer`), and a child is an end user. A section has pages for one reader (PC-PLAN-READER). A page for a child links only to pages for children, the start page, and the glossary. PC-READER gives a warning.
5. **The child form.** 5 steps at most and an image after each step are errors. One action in each step, 12 words in a sentence, and short words are warnings. A script cannot judge them well. The abstract terms go to a jargon test with the audience "kind van 8 tot 12 jaar".
6. **Screen images.** PC-SHOT is an error for an end-user how-to or tutorial with 4 or more steps and no `screenshot` or `mockup`. A start page without an image is an error too. A `mockup` is a screen from the design files. It passes the page run but blocks the release. A screenshot can replace it, or the owner sets `screens_from_design: yes`. The reason: a design can differ from the product, and the demo had English design labels.
7. **The task test moves to step 4.** The problem questions show the troubleshooting pages that the plan needs. PC-TASKS runs with `--plan`. A missing question set is an error for an end-user set, and no error for a developer set. PC-SEARCH runs in the page run of the whole set. Each word of a search must be the start of a word of the answer page. The check reads the title, the description, `search_terms`, and the text. The check splits words at a hyphen, as Pagefind does.
8. **Labels.** A label gets a source (i18n key or the screen) and a status (`confirmed` or `OPEN-n`). A design file is not a source. A page that uses an open label needs its ID in `blocked_by`. So the page stays a draft, and PC-STATUS blocks the release. A Dutch page with an English label of a confirmed row is an error. This closes defect 19 and the release block of review B.
9. **TODO (defect 3).** A TODO goes in an HTML comment. A visible TODO is now an error, also with `blocked_by`. This ends the loop between DR-13 and the site check A10. The comment must still go out of the HTML of the site: that is Q2.
10. **Lighter templates.** The summary box is optional for a how-to and a tutorial, and required for a process page and a quickstart. `Voorbereiding`, `Terugdraaien`, and `Eigenaar en versie` are optional. `Controleren of het werkt`, `Zie ook`, and the "Past dit niet?" line stay required for adults, because reviews A and B named them as strong parts.
11. **No "not applicable" (DR-49).** The roles table has only the roles that the process uses. A "niet van toepassing" cell or list item on an end-user page is PC-NA. A front matter value such as "onbekend" or "nog niet bekend" is PC-FM, and "nog niet bekend" in the text is PC-LEAK.
12. **Contract version (defect 12).** `page-types.md` has the section "Call contract" with version 2. Each page skill that reads it gives the line `Contract: 2`. An old installed page skill has no such line, so Audit row R2 fails. The version comes from the copy of `page-types.md` in each skill, so one source holds the number.
13. **OPEN rows (defect 17).** One row for all house defaults that nobody confirmed, one row for each fact of the product.
14. **PC-TERMS (defect 16).** A term in alt text, or in the text of a link to another page, is not its first use. In a table, a glossary link for the term in another row of the table is enough.
15. **Left for Q2:** a start block for children with big buttons (review A). It is a site part.

## Checks

```text
$ python3 scripts/sync_shared.py && python3 scripts/sync_shared.py --check
90 skills checked, 19 updated.
90 skills checked, 0 stale.
$ python3 -m unittest tests.test_pagecheck tests.test_pagecheck_rules tests.test_pagecheck_readers   (scratch copy with the patch)
Ran 37 tests in 1.537s
OK
$ python3 -m unittest discover -s tests   (repository, test files not patched)
Ran 975 tests in 51.374s
FAILED: 19 in test_pagecheck and test_pagecheck_rules (old fixture), 9 Playwright UX tests (Chromium does not start)
$ python3 -m unittest discover -s tests   (scratch copy with the patch)
Ran 989 tests: the 9 Playwright UX tests fail; test_cirun, test_angular_checks, test_dev_team_evals, and
test_reviewflow_evals fail only in the scratch copy (they need the git root) and pass in the repository
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ pagecheck.py --profile developer (evals/dev-docs/fixtures/mergeguard-dev)
pagecheck: 0 errors, 0 warnings | run=page
```

doccheck `--level standard` gives 0 errors and 0 warnings on each Markdown file that I changed. These are the 4 shared files, `doc-manual/SKILL.md`, its 4 references, the 6 page skill files, and this report.

A fresh reviewer (sub-agent) read the change. I fixed these findings:

- MDX tags and imports gave false PC-CODE-NAME findings.
- A search with digits or a hyphen did not match.
- A label in a menu path skipped PC-LABELS, and a link with `/nl/` skipped PC-READER.
- PC-NA missed a list item, and a "not applicable" role gave two findings.

 I did not fix its back-compat note: see the open points.

## Open points

1. **Back-compat.** A doc set of phase 1 or 2 gets many new errors, as I intended. Examples are PC-H1 on each page, PC-SHOT, PC-TASKS, PC-ROLES, and PC-LABELS in the release run. The CHANGELOG of 2.4.0 needs a part "Migrate from 2.3". It says to remove the body H1 and to quote values. It also says to add `search_terms`, the question set, the screen images, and the label columns.
2. The version, the CHANGELOG entry, the README table, and `docs/work/dev-docs/edit-log.md` are not changed. The coordinator of release 2.4.0 does that.
3. No eval run. The success test is a new demo run with the three reviews. Eval cases for a child page and for the search test are still to write.
4. PC-CODE-NAME flags a brand with an inner capital (iPhone, PowerPoint) until the brand is in `names`. The message says so.
5. PC-SEARCH is a model of the site search, not Pagefind itself. Q2 can add a search check on the built site (review B, B15).
6. A session with the intent for `tests/` and `doc-site/` must apply the test files and the Q2 patch.
