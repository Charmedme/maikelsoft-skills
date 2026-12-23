# Build report: package P0

Package P0 of phase 1 ([concept](../concept.md), section 9.1). Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Change |
|---|---|
| `shared/language.md` | Gaps 1, 5, 6, and 11 of concept section 5.1. The audience rule and "never mix je and u". The Dutch spelling rule, and the numbers and dates rule |
| `shared/workflow.md` | Step 1 takes the call contract of `doc-manual` or `update-docs` and asks no question. Without a contract, the audience is `developer`. Step 8 gives only the path and the checker line under a contract |
| `plugins/dev-docs/shared/page-types.md` | New. Type list with writers and parts, front matter, summary box, H2 headings, title rules, slug rules |
| `plugins/dev-docs/shared/doc-rules.md` | New. Rules DR-1 to DR-35 for all docs, DR-40 to DR-44 for end users, DR-51 to DR-56 for developers, each with its check |
| `plugins/dev-docs/shared/gates.md` | New. The 5 gate questions, the answer rules, the unattended run, the 8 reviewers with their brief and verdicts |
| `plugins/dev-docs/shared/style-template.md` | New. The machine format and the templates of the 7 meta files, with the keys and the recommended answers |
| Copies made by the sync | `references/language.md` of each skill, and the workflow block in the `SKILL.md` of the 9 page skills |

`scripts/sync_shared.py` and its test did not change.

## Decisions

1. **The workflow block names no dev-docs shared file.** The block is in the `SKILL.md` of 9 page skills. A file name in it copies that file into all 9, also into `doc-adr`. Package P2 must name `doc-rules.md` and `page-types.md` in the 5 page skills of section 1.4.
2. **The sync stays as it is.** The plugin folder rule matches a plain substring, not the boundary rule of `NAMED_COPIES`. A test in the scratch folder showed it: a skill that names `my-gates.md` also gets `gates.md`. No planned file name has this problem (`site-rules.md` does not contain `doc-rules.md`). So no change is necessary. The patch is one line: `names(text, src.name)` instead of `src.name in text`, with 2 tests. The Agent Mesh refused the edit, because `scripts/sync_shared.py` is outside the declared intent.
3. **`set-workflow.md` is not in P0.** The P0 row of section 9.1 lists it, but sections 1.5 and 9.1 (P3) put it in `doc-manual/references/`. The brief also says so.
4. **The summary box applies to 4 types.** The grill rule PC-SUMMARY names no type. `page-types.md` asks the box for `tutorial`, `quickstart`, `how-to`, and `process`. The types `start` and `explanation` get a summary line, as section 4.3 says.
5. **Page language.** The checker gets the language from the first folder (`nl/` or `en/`), else from `source_language`. The concept did not say.
6. **Front matter is flat.** One `key: value` on each line, lists as comma lists, so that a stdlib parser reads it. `audience` is `end-user` or `developer`, then the role IDs.
7. **Value formats of `style.md`.** `ui_verb` and `date_format` are `<lang>=<value>` comma lists. An approval with the words `open` is no answer. IDs are `OPEN-n`, `Dn`, `Fn`. A hash is SHA-256 as 64 lower-case hex characters.
8. **Paragraph length (gap 10) and code samples (gap 14)** are in the audience sections of `doc-rules.md`. Each applies to one audience.
9. **The gate question can use "u".** The fixed Dutch questions use "je". When `pronoun` is `u`, the skill asks the same question in the u-form.
10. **Reviewer selection.** `gates.md` adds which reviewer runs for which work (for example the procedure check only with how-to pages). The concept gave no selection.

A fresh reviewer read the files (verdict fail, 3 blocking findings). I fixed each blocking finding: the order in step 1 of the workflow, the page language and the optional heading, and the front-matter format. The duplicate rules now point to their one source (`language.md` or `style-template.md`).

## Command output

```text
$ python3 scripts/sync_shared.py
88 skills checked, 9 updated.
$ python3 scripts/sync_shared.py --check
88 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 797 tests in 128.770s
OK (skipped=1)
$ python3 shared/doccheck.py --level standard <each changed file>
plugins/dev-docs/shared/doc-rules.md: 0 errors, 0 warnings
plugins/dev-docs/shared/gates.md: 0 errors, 0 warnings
plugins/dev-docs/shared/page-types.md: 0 errors, 0 warnings
plugins/dev-docs/shared/style-template.md: 0 errors, 0 warnings
shared/language.md: 0 errors, 0 warnings
shared/workflow.md: 0 errors, 0 warnings
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed (1 warning of the plugin directory: no icon)
$ claude plugin validate .
Validation passed
```

The first sync updated 86 files: the `language.md` copy of each skill of each plugin, and the 9 workflow blocks. The 2 MockupTests did not fail in this run.

## Open points

- **For P1 (pagecheck):** PC-APPROVE fails on an approval row with the words `open`. PC-SUMMARY applies only to the 4 types of decision 4. DR-41 (5 sentences for end users) has no checker rule. Add one, or keep it a check by hand. The default `title_verbs` list lives in `pagecheck_rules.py`.
- **For P2 (page skills):** name `doc-rules.md` and `page-types.md` in the 5 page skills and in `update-docs`. The sync rewrote the workflow block in the 9 page skills while P2 can work on 5 of them. Run the sync again after P2.
- **For the coordinator:** the sync patch of decision 2, if you want the boundary rule. The concept says "the same 9 skills" (section 1.5), but its list counts 8.
- **Release:** the new `language.md` copy is in the skills of each plugin. Their next release lists it in the changelog (concept section 9.2).
