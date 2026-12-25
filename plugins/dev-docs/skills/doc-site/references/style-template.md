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

The template shows example rows of a product "Planbord". Copy the headings and the columns. Write the rows of your own set, and remove each example row. The Terms row, the Open decisions row, the domain rule, `support@example.com`, and `planbord.example.com` are examples only.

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
| audience_line | ouder van een gezin die de app voor het eerst gebruikt |
| live_versions | 1 |
| contact | support@example.com |
| contractions | no |
| date_format | nl=20 december 2026, en=20 December 2026 |
| tokens_file | |
| faq_reason | |
| title_verbs | |
| names | Planbord, GitHub |
| reference_text | |
| allowed_domains | planbord.example.com |
| screens_from_design | no |
| product_runs | yes |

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
| design | calm |
| analytics | none |
| site_url | |
| freeze_date | |
```

The keys of Decisions, with their values and the recommended answer:

| Key | Value | Recommended answer |
|---|---|---|
| `languages` | Comma list of language codes, the source first (`nl, en`, `nl, en, de`) | The languages of the docs. `doc-manual` writes `nl` and `en`. Another language gets the translation checks and the site, and a human writer or translator. The static profile of `doc-site` builds one language: write only the source language (`nl`) |
| `source_language` | `nl` or `en` | `nl` for a Dutch market, `en` for developer docs |
| `pronoun` | `je` or `u` | `je` for SaaS and developer docs. `u` for public sector, finance, and formal B2B |
| `ui_verb` | `<lang>=<verb>` for each language | `en=select`. Dutch: `kies` for a list choice, `klik op` for a desktop-only product, `tik op` for mobile |
| `label_markup` | `bold` or `quotes` | `bold` |
| `menu_separator` | A sign | `>` |
| `audience` | `end-user` or `developer` | `end-user` for a manual, `developer` for developer docs |
| `audience_line` | One line in the source language: who reads the set, and what the reader already knows | Ask it in step 3. The jargon test of `gates.md` uses it as `<audience>`, so that no reviewer guesses the reader |
| `live_versions` | The number of product versions that the set describes at the same time | `1`. With 2 or more, each page has `applies_to`, and a new item has the label "Sinds versie 4.2" (DR-79, PC-SINCE). `doc-site` then shows a banner on an old build |
| `latest_url` | The URL of the build of the newest version, or empty | Empty. Needed when `live_versions` is 2 or more: the banner of an old build links to it |
| `version_links` | The build of each live version, for the version picker in the footer: `label URL`, separated by commas | Empty. Needed when `live_versions` is 2 or more: `2.0 https://example.org/, 1.0 https://example.org/1.0/` |
| `sdk_languages` | Comma list of the languages of the code samples (`curl, python, typescript`), or empty | Developer docs with an OpenAPI file or SDK pages: the languages of the SDKs. Else empty |
| `markdown_actions` | `yes` or `no`: a "Copy as Markdown" action on each page and a plain-text index of the site | `yes` for developer docs, `no` for a manual |
| `feedback_endpoint` | A URL on the host of the site that takes the "Was this page helpful" vote, or `none` | `none`: the report link of the about page stays the route |
| `contact` | An address or a URL | The support route of the product |
| `contractions` | `no` | `no` (house choice) |
| `date_format` | `<lang>=<example>` for each language | `nl=20 december 2026, en=20 December 2026` |
| `tokens_file` | A path from the root of the repository (`docs-site/tokens.css`), or empty | Empty until `doc-site` makes the site |
| `faq_reason` | The reason for a FAQ page, or empty | Empty: no FAQ page |
| `title_verbs` | Comma list of English verbs | Empty: `pagecheck.py` uses its default list |
| `names` | Comma list of proper nouns | The name of the own product first, then the names of other products in the text. PC-FACT reads a claim about a name after the first one as a fact |
| `reference_text` | The path of pages that the owner chose as the best text, or empty | Empty: no reference. With a path, the reviewers of the text compare the new pages with it, side by side |
| `allowed_domains` | Comma list of hosts | The hosts of the product |
| `screens_from_design` | `yes` or `no` | `no`. `yes` only when the owner confirms that the design files show the product as it ships. Then a `mockup` image can go into a release |
| `fm_map` | `old=new` pairs: the front-matter keys of a foreign set | Empty: the default map of `foreignset.py` (`eigenaar=owner`, `gecontroleerd=last_validated`) |
| `type_map` | `old=new` pairs: the type values of a foreign set | Empty: the default map (`uitleg=explanation`, `naslag=reference`, `handleiding=how-to`) |
| `product_runs` | `yes` or `no` | `yes` when a running product (test or production) exists. With `no`, a `mockup` with its design file in `source` and the caption "Voorbeeld" can go into a release, because no screen exists to capture |

- `banned` in Terms is a comma list of words that the pages do not use for the term. A site with more languages can add `banned_<lang>` for each language (for example `banned_en`). The search of that language then finds the term with the banned word (`src/search.json`).
- `explain` is `yes` for a term that a new reader does not know. Then each page explains it at its first use.
- An Open decisions row with `status` = `open` blocks each page that names its ID in `blocked_by`. Such a page stays `status: draft`.
- A try-it server of an API reference must have a row with `sandbox` = `yes`.
- `doc-site` fills the Design table. `design` is the design profile of the site (`calm` or `warm`), and `freeze_date` is the date of the G-design answer. `site_url` is the public URL of the site, or `open` until the human gives it: a release build needs a real URL.

## plan.md

```markdown
# Plan of the <set> docs

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths | reader | translate | track |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Start | Start | end-user | Team Docs | doc-manual | | draft | | | | |
| aan-de-slag/je-eerste-bord.md | tutorial | Je eerste bord maken | Aan de slag | end-user | Team Docs | doc-tutorial | | draft | | | | start |
| aan-de-slag/je-team-uitnodigen.md | tutorial | Je team uitnodigen | Aan de slag | end-user | Team Docs | doc-tutorial | | draft | | | | start |
| kanban/index.md | process | Werken met het bord | Kanban | end-user | Team Docs | doc-manual | kanban | draft | | | | |
| kanban/een-item-maken.md | how-to | Een item maken | Kanban | end-user | Team Docs | doc-howto | kanban | draft | taken/item-maken.md | | | |
| kinderen/een-klusje-afronden.md | how-to | Een klusje afronden | Voor kinderen | end-user | Team Docs | doc-howto | | draft | | child | | |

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

- The order of the rows is the order of the menu. Write the start page first, then each section with its process page before its roles page (PC-PLAN-ORDER).
- `path` is relative to the content folder, and it is the slug (`page-types.md`). It ends in `.md`, or in `.mdx` for a page with a site component, for example the process page with the diagram pair of `doc-site`.
- `writer` is the writer of the type in `page-types.md` (PC-PLAN-TYPE).
- `reader` is `adult` (empty is `adult`) or `child`. A section has pages for one reader only (PC-PLAN-READER). The column is optional, so a plan of an older run stays valid.
- `translate` is optional, after `reader`. Empty or `yes`: the page comes in each language of `languages`. `no`: the page stays in the source language. A list of codes (`de`) gives only these languages. Write `no` or a list only when the owner named that scope at G-plan (`gates.md`). Each other page needs its translation (PC-TRANS-MISSING), and a translated page links to no page without a translation (PC-TRANS-LINK).
- `track` is optional, after `translate`. It names a lesson of more pages, for example `start`. The pages of one track follow each other in one section, and each page links to the next one (PC-PLAN-TRACK, PC-TRACK-NEXT). `doc-site` then shows "Stap 2 van 3" ("Step 2 of 3") above the title. 3 tutorials or more in a row in one section get a track, unless the owner says no at G-plan: then write `no` in `track`. A plan with `track` also needs the column `translate`, which can be empty.
- `section` is the group of the page in the sidebar of the site. Use the terms of the Terms table: a section name that is a `banned` word of a term fails (PC-PLAN-SECTION). Example: no section "Taken" next to the term "klus".
- `process` is the ID of a row in Processes, or empty.
- `methods` is the number of methods of the subtopic. A subtopic with 2 or more processes in `used_by` and 2 or more methods gets its own section (PC-PLAN-SUB).
- A subtopic with 2 or more `methods` has method pages: each page of its section, except the overview page (`index.md`, else the first page). Each method page shows an image of its method (PC-METHOD-IMG). Give `methods` the number of method pages, not the number of methods that the overview names.

## labels.md

Only for the profile `manual`. One row for each UI label, as the product shows it, from the i18n resource files or the screens.

```markdown
# UI labels

## Labels

| label_nl | label_en | screen | source | status | proposal |
|---|---|---|---|---|---|
| Opslaan | Save | Item bewerken | src/i18n/nl.json: item.save | confirmed | |
|  | My day | Start | design/home.html | OPEN-6 | Mijn dag |
```

- `source` is the i18n file and the key, or the screen of the running product. A design file or a prototype is not a source for a label, because a design can change before the release.
- `status` is `confirmed`, `en`, or the `OPEN-n` row of the open decision about the label. `en` is a label that stays English on purpose: a column or a status of a tool of the reader (the board of the tracker). It needs no Dutch label and no proposal, and each page explains it once. A label without a source needs an `OPEN-n` status. Leave a label of a language empty only with an `OPEN-n` status.
- `proposal` is the Dutch label that `doc-ui-text` proposes in step 3, for each label that has no Dutch source. A Dutch set needs a Dutch label or a proposal in each row (PC-LABELS in the plan run). All open labels share one `OPEN-n` row, and G-plan shows the proposals.
- A Dutch page uses the Dutch label, else the proposal: "Kies **Mijn dag**." A page for a child and a heading never show an English label. A Dutch adult page uses an English label only when the row has no Dutch label and no proposal. Then the page explains it once: "Kies **My day** (je lijst van vandaag)." (PC-LABELS).
- A page that uses a label with an `OPEN-n` status has that ID in `blocked_by` (PC-LABELS). So the page stays a draft until the owner confirms the label.
- A release needs the Dutch label of the product in `label_nl` (PC-LABELS in the release runs). When the product team takes over the proposals, copy each proposal to `label_nl`, write the i18n file in `source`, and set `status` to `confirmed`.
- Two controls with the same English label and different Dutch labels get one row each, with their own `screen`. A page then uses the Dutch label of its screen.
- A label with a variable part keeps the placeholder of the i18n file: `{name} goedkeuren`. A page shows the label with a value ("Kies **Sam goedkeuren**."). PC-LABELS and PC-LABEL-NEW read the placeholder as any text.
- Put a label with an apostrophe in backticks in this file, for example `I'll do this now`. `pagecheck.py` reads the label without the backticks. doccheck reads it as code, not as a contraction.
- A release run needs the columns `source` and `status`. Older files without them pass the page run. The column `proposal` is optional for an English set. The optional columns keep this order: `source`, `status`, `proposal`.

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

| file | kind | signs | alt | legend | source | rounds | verdict | captured | lang |
|---|---|---|---|---|---|---|---|---|---|
| img/bord.svg | diagram | kolom, kaart, label | Het bord met vier kolommen, van Backlog tot Klaar. | yes | diagrams/bord.json | 1 | pass | 2026-12-21 | nl |
| img/item-opslaan-2x.png | screenshot | none | De knop Opslaan onder het formulier van een item. | no | Item bewerken, demo-state.json | 1 | pass | 2026-12-21 | nl |
```

- `kind` is `screenshot` (from the running product), `mockup` (a screen from the design files), `diagram`, `illustration` (start page), or `decorative`.
- A `mockup` names its design file in `source`. On the page, the first mockup has the image title "Voorbeeld" ("Example"), which the site shows as the caption: `![De knop Klaar](img/klaar.png "Voorbeeld")`. Then the reader knows that the image is a design (PC-IMG).
- A `mockup` blocks the release while the product runs (`product_runs: yes`): replace it with a screenshot. It can go into a release when `product_runs` is `no`, or when `screens_from_design` is `yes` (PC-IMG).
- `lang` is the language of the text in the image: `nl` or `en`. A page shows only images of its own language (PC-IMG). A design in another language gets the words of the page with the action `replace` of `crops.py`. The column is optional for older files.
- `captured` is the date of the screenshot or the mockup. Make the image again when a label in it or its design file changes. The column is optional for older files.
- `signs` is a comma list of the signs with meaning, or `none`.
- `legend` is `yes`, `no`, `alt`, or `page`. An image with signs has `yes`: the legend is on the image. An `illustration` with signs can have `alt`: the alt text names each sign ("De robot is de agent"). The caption stays short (owner lesson of 2026-12-22). With `page`, a part of the page with the heading "Tekens in de beelden" ("Signs in the images") names each sign. The owner accepts `alt` and `page` instead of a legend on the image, and the blind symbol test then gets the text too (`gates.md`).
- `source` is the spec, the template, or the screen of the image.
- `rounds` is the number of review rounds: 2 at most. A round that the owner asks for after round 2 counts apart: `2+1 owner`.
- `verdict` is `pass`, `fail`, or `open`.

## approvals.md

One row for each answer to a gate of `gates.md`.

```markdown
# Approvals

## Approvals

| date | gate | scope | words | ref |
|---|---|---|---|---|
| 2026-12-21 | G-plan | 24 pages in plan.md, style.md | ja | 3f2c1ab |
| 2026-12-21 | G-contact | +31 20 123 4567 | ja | 3f2c1ab |
```

- `gate` is `G-plan`, `G-contact`, `G-design`, `G-install`, `G-upgrade`, or `G-release`.
- A `G-contact` row has one e-mail address or one phone number in `scope`, as the page shows it. PC-CONTACT reads the last row of each address.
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
| Jargon test | pass | 0 blocks, 4 slows, 12 nit |

## Facts

| id | verdict | quote | fetched |
|---|---|---|---|
| F1 | SUPPORTED | "Pro: 100 requests per minute" | 2026-12-21 |
```

- `tokens_hash` has a value only when `tokens_file` in `style.md` has a value.
- The source verifier writes the Facts table. `verdict` is `SUPPORTED`, `WRONG`, or `NO SOURCE`.
