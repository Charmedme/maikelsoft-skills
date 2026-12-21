# Page types

This file gives the page types of a doc set and the front matter of each page. It also gives the required headings and the rules for titles and slugs. `pagecheck.py` reads the same lists. When you change a list here, change the checker too.

## Contents

- Type list
- Front matter
- Summary box
- Headings
- Titles
- Slugs and redirects

## Type list

Use only the types of this list. Each page has one type. `pagecheck.py` fails on another value (PC-FM). The writer is the skill that writes the page. A page skill writes only its own types.

| Type | Writer | Required parts, in order |
|---|---|---|
| `start` | doc-manual | Summary line, cards (6 or fewer), a link to the help route |
| `tutorial` | doc-tutorial | Summary box, before you start, step groups with a result line each, next steps |
| `quickstart` | doc-tutorial | Summary box, authentication, one request, the response, next steps (2 or 3) |
| `how-to` | doc-howto | Summary box, before you start, steps, make sure that it works, roll back when data changes, the "when this does not fit" line, related |
| `process` | doc-manual | Summary box, the process in one diagram with a legend, the roles table, the tasks of the process as links |
| `explanation` | doc-explanation | Summary line, the whole first, the parts, a decision table when a choice exists |
| `reference` | doc-reference | One intro sentence, entries in one fixed format |
| `glossary` | doc-reference | Entries: term, a definition in one sentence, the term in the other language, a link |
| `troubleshooting` | doc-howto | Symptom title, applies to, cause, fix, verify, still stuck |
| `whats-new` | doc-changelog | Dated entries, newest first, in the words of the user |
| `changelog` | doc-changelog | Keep a Changelog form. Each breaking change has a mark |
| `api-reference` | generated | Comes from the OpenAPI file. Nobody writes it by hand |
| `about` | doc-manual | Owner, check date, product version, how to report an error. No local paths. Also the Support page of developer docs |
| `faq` | doc-howto | Only with a row `faq_reason` in `style.md`. Each answer links to the page that owns the topic |

SDK pages use the types `how-to` (install, configure) and `reference`. A quickstart is not a tutorial: it stops at the first working call, in about 600 words.

## Front matter

Each page starts with YAML front matter. Write it flat: one `key: value` on each line, with no value on more than one line. Write a list as a comma list on the same line. The fields are a one-way door: a site and its checks depend on them, so do not rename a field.

| Field | Required | Value |
|---|---|---|
| `title` | each page | The title rules of this file |
| `description` | each page | 100 to 160 characters |
| `type` | each page | One value of the type list |
| `owner` | each page | A person or a team |
| `last_validated` | each page | Date (YYYY-MM-DD). A person sets it after a check of the facts |
| `audience` | each page | `end-user` or `developer`, then the role IDs of `plan.md` when the set has roles: `end-user, po, dev` |
| `status` | each page | `draft` or `ready` |
| `applies_to` | the types tutorial, quickstart, how-to, reference, and troubleshooting | Product version, plan, or platform |
| `samples_tested` | developer pages with code | The CI job that runs the samples, or `no` |
| `source_commit` | each translated page | The commit of the source page |
| `blocked_by` | optional | The ID of an open decision in `style.md`, for example `OPEN-3` |
| `slug` | never | The file path is the slug |

This is an example for a Dutch task page:

```yaml
---
title: Een project instellen
description: Zo stel je een nieuw project in, met de naam, de leden en de kolommen van het bord, voordat je het eerste item maakt.
type: how-to
owner: Team Docs
last_validated: 2026-12-21
audience: end-user
status: draft
applies_to: Planbord 4.2
---
```

- A new page gets `status: draft`. Only `doc-manual` sets `status: ready`, after the G-release gate.
- A draft page builds in the preview, with a badge and without a sidebar entry. CI fails a release build that has a draft page.
- Use Starlight `draft: true` only for a page that never ships.

## Summary box

The summary box is a callout directly under the H1, before any picture. The types `tutorial`, `quickstart`, `how-to`, and `process` need it (PC-SUMMARY). It has 4 lines with labels that have no pronoun, so they work with "je" and with "u".

This is the Dutch form:

```markdown
:::note[In het kort]
**Doel:** een project klaarzetten voor het team.
**Voor wie:** projectleiders.
**Wanneer:** voordat het team het eerste item maakt.
**Vooraf nodig:** een account met de rol Beheerder.
:::
```

The English form is `:::note[In short]` with the labels `**Goal:**`, `**For:**`, `**When:**`, and `**Needs:**`. The Goal line does not repeat the title (PC-SUMMARY).

The types `start` and `explanation` have a summary line instead: one sentence under the H1 that says what the page gives.

## Headings

These are the H2 headings that PC-PARTS requires, in this order. The backticks are not part of the heading. A heading without a pronoun works with "je" and with "u". The strings are a one-way door, because the checker matches them exactly.

The language of a page comes from the first folder of its path (`nl/` or `en/`). Without such a folder, it is `source_language` of `style.md`.

| Type | Dutch | English |
|---|---|---|
| `tutorial` | `Voorbereiding`, `Volgende stappen` | `Before you start`, `Next steps` |
| `quickstart` | `Authenticatie`, `Eerste aanroep`, `Antwoord`, `Volgende stappen` | `Authentication`, `First request`, `Response`, `Next steps` |
| `how-to` | `Voorbereiding`, `Stappen`, `Controleren of het werkt`, `Terugdraaien`, `Zie ook` | `Before you start`, `Steps`, `Make sure that it works`, `Roll back`, `Related` |
| `process` | `Het proces`, `Rollen`, `Taken` | `The process`, `Roles`, `Tasks` |
| `troubleshooting` | `Oorzaak`, `Oplossing`, `Controleren`, `Lukt het nog niet?` | `Cause`, `Fix`, `Verify`, `Still stuck?` |
| `about` | `Eigenaar en versie`, `Een fout melden` | `Owner and version`, `Report an error` |

- A how-to has the heading `Terugdraaien` or `Roll back` only when the steps change data. When it is there, it is in this order.
- The "when this does not fit" line of a how-to starts with "Past dit niet?" or "When this does not fit:". It names the page for the other case.
- The roles table of a process page has the columns "Rol, Status, Wat de rol inbrengt" or "Role, Status, What the role brings".
- A status in the roles table is "verplicht", "optioneel", or "niet van toepassing". In English it is "required", "optional", or "not applicable". An optional role says in the third column what it adds.
- The other types have free headings. PC-PARTS checks only the summary and that a reference or explanation page has no numbered steps.

## Titles

- A task title is a verb and an object. English uses the bare infinitive: "Create an invoice". Dutch puts the object first and the infinitive last: "Een factuur maken".
- A concept title is a noun phrase: "Statussen van een item". Do not use "Overview" or "Inleiding" alone, because such a title does not tell the reader the topic.
- A troubleshooting title is the symptom in the words of the user, or the exact error text: "Je kunt niet inloggen", "Error: 401 Unauthorized".
- A title has no command, no code, and no name of a product feature. "De wizard /setup doorlopen" becomes "Een project instellen" (PC-TITLE-CODE).
- Use sentence case. In Dutch, only the first word and proper nouns get a capital (PC-CASE).
- A title has fewer than 70 characters. A navigation label has 30 characters or fewer.
- A child title does not repeat the parent title.
- Siblings in one navigation group have one form: all tasks, or all nouns.

## Slugs and redirects

- The file path is the slug: lower case, ASCII, words joined by `-`, in the source language. Example: `taken/een-project-instellen.md`.
- A translated page has the same path under `en/` or `nl/`, so that the site finds the pair.
- A renamed page keeps its old path in the `old_paths` column of `plan.md`. The site writes a redirect for each old path.
