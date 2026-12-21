# Build report: package P2

Package P2 of phase 1 ([concept](../concept.md), sections 1.3, 1.4, and 9.1). Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Change |
|---|---|
| `plugins/dev-docs/skills/doc-tutorial/SKILL.md` | Section "Audience and page type". Template 1: quickstart |
| `plugins/dev-docs/skills/doc-howto/SKILL.md` | Audience section with the summary box for end users. The "When this does not fit" line. Template 2: troubleshooting page |
| `plugins/dev-docs/skills/doc-reference/SKILL.md` | "Not for" line in the description. Audience section. Deprecation fields. Template 3: glossary entry. Template 4: settings reference |
| `plugins/dev-docs/skills/doc-explanation/SKILL.md` | Audience section. The form "How it works for end users" |
| `plugins/dev-docs/skills/doc-changelog/SKILL.md` | Audience section. A third output: the "What is new" page (type `whats-new`) with its template |
| `plugins/dev-docs/skills/update-docs/SKILL.md` | "Not for" line. The inventory skips `docs/_meta/`. The classify step gets the new page types and the routing to `doc-manual` and `doc-site`. The plan gets an audience column. Step 6 gives the call contract |
| Copies made by the sync | `references/doc-rules.md` and `references/page-types.md` in the 6 skills |

Each `SKILL.md` names `doc-rules.md` and `page-types.md`. The workflow block names neither file. No file of P1 (`pagecheck*.py`, `tests/test_pagecheck.py`) or P3 (`doc-manual`) changed. No skill named `doc-devportal`.

## Decisions

1. **The default keeps the current behaviour.** Without a call contract and with the audience `developer`, a skill reads no new file and uses its old template. The new files and rules apply only with a call contract or with the audience `end-user`. The concept says that `developer` selects a section of `doc-rules.md`. But DR-53 adds front matter, and that changes the output of a single page. So the developer section applies only under a contract.
2. **`page-types.md` wins over a template.** Under a contract, a page skill reads `page-types.md`. An example is the summary box of a tutorial. When the template of the skill differs, `page-types.md` is correct, because the set checker reads it. So the old templates did not change, and each rule has one source.
3. **New templates stay in `SKILL.md`.** The old templates are there too. The largest `SKILL.md` has 10,052 bytes and 125 lines. The limit is 20,000 bytes and 500 lines. A file in `references/` adds a second place to look (W5).
4. **The summary box is not in the default how-to template.** Concept section 1.4 gives doc-howto the summary box. The skill adds it for the audience `end-user` and under a contract. A default how-to page stays as it was, so the evals 7, 9, 10, and 17 do not change.
5. **"When this does not fit" goes before "Related".** That is the order of `page-types.md`. A fresh reviewer found my first version under the first sentence.
6. **The glossary entry gives the other language only in a set with two languages.** `page-types.md` asks for the term in the other language. A set with one language has no such term.
7. **`update-docs` names a need for `doc-manual` or `doc-site` in one row and does not plan its pages.** When the skill is not installed (`doc-site` comes in phase 2), the need is an open question. One quickstart page still goes to `doc-tutorial`.
8. **`update-docs` does not name `pagecheck.py`.** Concept section 1.5 says that `update-docs` names it. The brief told me not to touch the P1 files. A name in `SKILL.md` makes the sync copy the file. When P1 completes the checker, P1 or the coordinator adds the name.
9. **The call contract of `update-docs` gives the format of the row.** The workflow block says that a contract gives the format Markdown. `update-docs` asks the format question, so it passes the answer. Under a Markdown answer, the two agree.
10. **The descriptions of doc-tutorial, doc-howto, doc-explanation, and doc-changelog did not change.** The concept changes only two descriptions.

A fresh reviewer read the 6 files. Verdict pass, with 11 minor findings. I fixed 9 of them. Finding 6 stays open by decision 4: the summary box in the default templates. The audience section is the same in 5 skills, because each skill must work alone.

## Command output

```text
$ python3 scripts/sync_shared.py
88 skills checked, 12 updated.
$ python3 scripts/sync_shared.py --check
88 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 797 tests in 130.600s
OK (skipped=1)
$ python3 shared/doccheck.py --level standard <each changed SKILL.md>
doc-tutorial/SKILL.md: 0 errors, 0 warnings
doc-howto/SKILL.md: 0 errors, 0 warnings
doc-reference/SKILL.md: 0 errors, 0 warnings
doc-explanation/SKILL.md: 0 errors, 0 warnings
doc-changelog/SKILL.md: 0 errors, 0 warnings
update-docs/SKILL.md: 0 errors, 0 warnings
$ python3 plugins/dev-build/skills/build-skill/scripts/skillcheck.py <each skill folder>
0 errors, 1 warning (SK-TOC on references/page-types.md); update-docs also SK-PORT (argument-hint, as before)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed (1 warning of the plugin directory: no icon)
```

`shared/` did not change, so `claude plugin validate .` was not necessary. The 2 MockupTests did not fail in this run.

## Open points

- **For P0 or the coordinator:** `page-types.md` has 121 lines and no "Contents" heading. `skillcheck.py` gives SK-TOC in each skill that has the copy. Add a "Contents" section to the source in `plugins/dev-docs/shared/`.
- **For P1 or the coordinator:** name `pagecheck.py` in `update-docs` (decision 8), then run the sync.
- **For P4:** no eval ran for this package. Cases 23-27 test the audience setting and the templates. The existing evals 1-22 did not run again. The default path did not change (decision 1).
- **Mesh:** session `maikel-maikelsoft-skills-0643` had an intent on `plugins/dev-docs/skills/doc-howto/` at the start. The mesh refused my first edit there. I sent a message. The second edit passed a minute later.
- **Release:** the version, the CHANGELOG entry, and the edit-log row of phase 1 wait for the end of the phase (concept section 9.1).
