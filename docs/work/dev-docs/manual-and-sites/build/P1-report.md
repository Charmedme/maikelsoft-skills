# Build report: package P1

Package P1 of phase 1 ([concept](../concept.md), section 9.1): the checker `pagecheck.py` and its tests. Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Lines | Change |
|---|---|---|
| `plugins/dev-docs/shared/pagecheck.py` | 376 | New. The command line, the parsers of the front matter and the meta tables, the plan rules, and the release rules |
| `plugins/dev-docs/shared/pagecheck_rules.py` | 496 | New. The page rules, the type list, the headings, and the word lists |
| `tests/test_pagecheck.py` | 410 | New. The fixture sets, the 4 runs, the exit codes, the parser, and odd input |
| `tests/test_pagecheck_rules.py` | 159 | New. The match and no-match cases of each rule, in Dutch and in English |
| Copies made by the sync | | `doc-manual/scripts/pagecheck.py` and `pagecheck_rules.py`, because the `SKILL.md` of P3 names both files |

`scripts/sync_shared.py` copies a `.py` file of `plugins/dev-docs/shared/` into `scripts/` of each skill whose `SKILL.md` names the file. I read the code and saw the copy in `doc-manual/scripts/`.

## Decisions

The 3 notes of the P0 report:

1. **An approval row with `open` is no answer.** PC-APPROVE accepts a row only when its words start with a yes word: `ja`, `yes`, `akkoord`, `goedgekeurd`, `approved`, or `ok`. Praise (`mooi`), `open`, and `nee` fail.
2. **PC-SUMMARY applies to 4 types:** `tutorial`, `quickstart`, `how-to`, and `process`.
3. **DR-41 stays a manual check.** The script `doccheck.py` already counts the sentences of a paragraph. It gives an error for a paragraph of 7 sentences or more. A second counter in `pagecheck.py` can split sentences in a different way. Then the two checkers give two answers for one paragraph. `doc-rules.md` already says "by hand", so no file changes.

The choices where the concept is not clear:

4. **Command line.** Each run needs `--profile`. `--meta` and `--content` have the defaults of concept section 2.1. With no PATH, the script checks each page of the content folder. `--list-absolutes` gives the lines for the rule cases reviewer. `--today` is for the tests.
5. **Exit code 2.** The script needs `style.md` and `plan.md`. The page run and the release run of the profile `end-user` also need `labels.md`. The other meta files are optional: a missing file is an empty table. These cases also give exit 2:
   - a table with other columns
   - a PATH outside the content folder
   - a set with no page
   - a `source_language` that is not `nl` or `en`
6. **The split of the code.** The page rules are in `pagecheck_rules.py`. The plan rules and the release rules read the whole set, so they are in `pagecheck.py`. A skill must name both files, because the sync copies only a named file. Without `pagecheck_rules.py`, the script stops with exit 2 and a message.
7. **Two test files.** One test file was over 500 lines. The second file has the name of the second module (`test_pagecheck_rules.py`), as `CLAUDE.md` asks. The mesh intent of this session now includes it.
8. **Title length.** `page-types.md` and the concept say "fewer than 70 characters", and the grill says "more than 70". The script follows `page-types.md`: an error at 70 characters or more.
9. **Navigation label.** The front matter has no field for it. The script uses the `section` of `plan.md`, which is the label of the group. The limit is 30 characters. The script checks each section one time.
10. **PC-LEAK.** On a developer page, `localhost` in inline code is code. A local path in inline code or in a link target passes. A key pattern is an error at each place. `komt hier` is an error only before `zodra`, `nog`, `later`, or `straks`, or at the end. `style.md` has no key for the OpenAPI file. So the rows of its table "Try-it servers" give the servers.
11. **PC-FACT in the release run** also needs the verdict `SUPPORTED`. A fact that the verifier marks `WRONG` fails, also with a quote.
12. **PC-APPROVE.** The G-release row needs a yes and a date on or after the G-plan date. The script does not compare the scope with the pages, because the scope is free text. The date of a page is the date of its first commit, from `git log --diff-filter=A --follow`. Without git, the script skips this part.
13. **The other rules.** `--release --pre` also runs the plan rules ("all rules"). PC-LEN: 2 or more H3 headings under the steps are variant headings, and they stop the second warning. PC-CODE skips an HTML or JSX tag line before a code block. A block directly after another block (the output) needs no intro. PC-NL: with no `pronoun` in `style.md`, the form that the page uses most wins. PC-METHOD-IMG: the overview page is the `index` page of the section, else its first row.

A fresh reviewer read the code and the tests. The verdict was no blocking findings, with 7 points to fix and 9 small points. I fixed each point, except two.

The Dutch title rule (point 9) stays as the grill gives it: the last word ends in "en". It is a warning, and a looser rule lets the match example pass. Point 15 (the length of 70) is an open point for the grill. I added tests for the gaps that the reviewer found.

## Command output

```text
$ python3 scripts/sync_shared.py
89 skills checked, 2 updated.
$ python3 scripts/sync_shared.py --check
89 skills checked, 0 stale.
$ python3 -m unittest tests.test_pagecheck tests.test_pagecheck_rules
Ran 23 tests in 0.858s
OK
$ python3 -m unittest discover -s tests
Ran 820 tests in 127.874s
OK (skipped=1)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed (1 warning of the plugin directory: no icon)
$ claude plugin validate .
Validation passed
```

The 2 MockupTests did not fail in this run. A run of the page rules on the READMEs and the docs in `docs/` of this repository gave no word-rule finding on normal text. It found only the quoted match examples in the grill and the design file, and real long titles.

## Open points

- **For the coordinator:** align the grill (PC-TITLE-CODE "more than 70") with `page-types.md` ("fewer than 70").
- **For P2 and P3:** a `SKILL.md` that names `pagecheck.py` must also name `pagecheck_rules.py`. The `SKILL.md` of `doc-manual` names both. `update-docs` does not name `pagecheck.py` yet (concept section 1.5).
- **For P4:** the fixture sets in `tests/test_pagecheck.py` can be a start for the eval fixtures. They are a Dutch manual with English pages, and an English developer set.
- The skill `dev-build:build-skill` was not used, because this package has no skill text or reference text.
