# Templates of the meta files

The meta files of a doc set are in `docs/_meta/<set>/`, with `<set>` = `manual` or `developer`. They are the one source of the decisions of the set. `pagecheck.py` reads their tables, so keep the machine format exactly.

## Contents

- Machine format
- style.md
- plan.md
- labels.md
- facts.md
- images.md
- approvals.md
- verify.md

## Machine format

- Each meta file is Markdown. It starts with one H1 and passes `doccheck.py`.
- A table follows an H2 with the exact name of this file. The first row has the column names of this file, in this order.
- A date is YYYY-MM-DD.
- A list in a cell is a comma list: `git, kanban`.
- An empty cell has no value. A key with no value uses the default of this file.
- A hash is the SHA-256 of the file bytes, as 64 lower-case hex characters (`sha256sum style.md`).
- An ID has a prefix and a number: `OPEN-3` (open decision), `D1` (domain rule), `F12` (fact). Do not use an ID again after you remove its row.

## style.md

The skill asks each open decision one time, in one message, with the recommended answer. Write each answer in the Decisions table. When nobody can answer, write the recommended answer and add a row to Open decisions.

```markdown
# Style of the <set> docs

## Decisions

| key | value |
|---|---|
| languages | nl, en |
| source_language | nl |
| pronoun | je |
| ui_verb | nl=kies, en=select |
| label_markup | bold |
| menu_separator | > |
| audience | end-user |
| contact | support@example.com |
| contractions | no |
| date_format | nl=20 december 2026, en=20 December 2026 |
| tokens_file | |
| faq_reason | |
| title_verbs | |
| names | Planbord, GitHub |
| allowed_domains | planbord.example.com |

## Terms

| term_nl | term_en | definition | explain | banned |
|---|---|---|---|---|
| bord | board | Het overzicht van alle items van een project, in kolommen. | no | kanban-bord, planbord |

## Domain rules

| id | rule |
|---|---|
| D1 | Een hotfix herstelt een bestaande functie en voegt niets nieuws toe. |

## Open decisions

| id | question | owner | date | status |
|---|---|---|---|---|
| OPEN-1 | Gebruiken we "je" of "u"? | Productowner | 2026-12-21 | open |

## Try-it servers

| url | sandbox |
|---|---|

## Design

| key | value |
|---|---|
| profile | manual |
| accent | |
| font | |
| analytics | none |
| freeze_date | |
```

The keys of Decisions, with their values and the recommended answer:

| Key | Value | Recommended answer |
|---|---|---|
| `languages` | Comma list of `nl`, `en` | The languages of the product UI |
| `source_language` | `nl` or `en` | `nl` for a Dutch market, `en` for developer docs |
| `pronoun` | `je` or `u` | `je` for SaaS and developer docs. `u` for public sector, finance, and formal B2B |
| `ui_verb` | `<lang>=<verb>` for each language | `en=select`. Dutch: `kies` for a list choice, `klik op` for a desktop-only product, `tik op` for mobile |
| `label_markup` | `bold` or `quotes` | `bold` |
| `menu_separator` | A sign | `>` |
| `audience` | `end-user` or `developer` | `end-user` for a manual, `developer` for developer docs |
| `contact` | An address or a URL | The support route of the product |
| `contractions` | `no` | `no` (house choice) |
| `date_format` | `<lang>=<example>` for each language | `nl=20 december 2026, en=20 December 2026` |
| `tokens_file` | A path, or empty | Empty until `doc-site` makes the site |
| `faq_reason` | The reason for a FAQ page, or empty | Empty: no FAQ page |
| `title_verbs` | Comma list of English verbs | Empty: `pagecheck.py` uses its default list |
| `names` | Comma list of proper nouns | The product names and the names of other products in the text |
| `allowed_domains` | Comma list of hosts | The hosts of the product |

- `banned` in Terms is a comma list of words that the pages do not use for the term.
- `explain` is `yes` for a term that a new reader does not know. Then each page explains it at its first use.
- An Open decisions row with `status` = `open` blocks each page that names its ID in `blocked_by`. Such a page stays `status: draft`.
- A try-it server of an API reference must have a row with `sandbox` = `yes`.
- `doc-site` fills the Design table. `freeze_date` is the date of the G-design answer.

## plan.md

```markdown
# Plan of the <set> docs

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths |
|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Start | Start | end-user | Team Docs | doc-manual | | draft | |
| kanban/index.md | process | Werken met het bord | Kanban | end-user | Team Docs | doc-manual | kanban | draft | |
| kanban/een-item-maken.md | how-to | Een item maken | Kanban | end-user | Team Docs | doc-howto | kanban | draft | taken/item-maken.md |

## Roles

| id | title | page |
|---|---|---|
| po | Productowner | naslag/rollen.md |

## Processes

| id | title | page |
|---|---|---|
| kanban | Werken met het bord | kanban/index.md |

## Subtopics

| id | title | section | used_by | methods |
|---|---|---|---|---|
| git | Git | Git | kanban, release | 3 |
```

- `path` is relative to the content folder, and it is the slug (`page-types.md`).
- `writer` is the writer of the type in `page-types.md` (PC-PLAN-TYPE).
- `process` is the ID of a row in Processes, or empty.
- `methods` is the number of methods of the subtopic. A subtopic with 2 or more processes in `used_by` and 2 or more methods gets its own section (PC-PLAN-SUB).

## labels.md

Only for the profile `manual`. One row for each UI label, as the product shows it, from the i18n resource files or the screens.

```markdown
# UI labels

## Labels

| label_nl | label_en | screen |
|---|---|---|
| Opslaan | Save | Item bewerken |
```

## facts.md

One row for each fact about another product, host, or API. The page marks the fact with a fact marker (DR-11 of `doc-rules.md`).

```markdown
# Facts

## Facts

| id | fact | url | fetched | condition |
|---|---|---|---|---|
| F1 | The Example API allows 100 requests per minute on the Pro plan. | https://api.example.com/docs/limits | 2026-12-21 | Pro plan |
```

## images.md

One row for each image.

```markdown
# Images

## Images

| file | kind | signs | alt | legend | source | rounds | verdict |
|---|---|---|---|---|---|---|---|
| img/bord.svg | diagram | kolom, kaart, label | Het bord met vier kolommen, van Backlog tot Klaar. | yes | diagrams/bord.json | 1 | pass |
```

- `kind` is `screenshot`, `diagram`, or `decorative`.
- `signs` is a comma list of the signs with meaning, or `none`.
- `legend` is `yes` or `no`. An image with signs has `yes`.
- `source` is the spec, the template, or the screen of the image.
- `rounds` is the number of review rounds: 2 at most.
- `verdict` is `pass`, `fail`, or `open`.

## approvals.md

One row for each answer to a gate of `gates.md`.

```markdown
# Approvals

## Approvals

| date | gate | scope | words | ref |
|---|---|---|---|---|
| 2026-12-21 | G-plan | 24 pages in plan.md, style.md | ja | 3f2c1ab |
```

- `gate` is `G-plan`, `G-design`, `G-install`, `G-upgrade`, or `G-release`.
- `words` are the exact words of the human, or `open` when nobody could answer.
- `ref` is the commit or the preview URL.

## verify.md

The last verify run. Each run replaces the file.

```markdown
# Verify run

## Run

| key | value |
|---|---|
| date | 2026-12-21 |
| style_hash | <SHA-256 of style.md> |
| tokens_hash | |

## Reviewers

| reviewer | verdict | findings |
|---|---|---|
| Jargon test | pass | 0 |

## Facts

| id | verdict | quote | fetched |
|---|---|---|---|
| F1 | SUPPORTED | "Pro: 100 requests per minute" | 2026-12-21 |
```

- `tokens_hash` has a value only when `tokens_file` in `style.md` has a value.
- The source verifier writes the Facts table. `verdict` is `SUPPORTED`, `WRONG`, or `NO SOURCE`.
