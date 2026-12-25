# Page types

This file gives the page types of a doc set and the front matter of each page. It also gives the required headings and the rules for titles and slugs. `pagecheck.py` reads the same lists. When you change a list here, change the checker too.

## Contents

- Type list
- Front matter
- Summary box
- Headings
- Pages for a child
- Titles
- Slugs and redirects
- Call contract

## Type list

Use only the types of this list. Each page has one type. `pagecheck.py` fails on another value (PC-FM). The writer is the skill that writes the page. A page skill writes only its own types.

| Type | Writer | Required parts, in order |
|---|---|---|
| `start` | doc-manual | Summary line, a hero image or an illustration, cards (6 or fewer), a link to the help route |
| `tutorial` | doc-tutorial | What you will learn (3 to 6 results), step groups with a result line each, next steps. Optional: summary box, before you start |
| `quickstart` | doc-tutorial | Summary box, authentication, one request, the response, next steps (2 or 3) |
| `how-to` | doc-howto | Steps, make sure that it works, the "when this does not fit" line, related. Optional: summary box, before you start, roll back |
| `process` | doc-manual | Summary box, the process in one diagram with a legend, the roles table, the tasks of the process as links |
| `explanation` | doc-explanation | Summary line, the whole first, the parts, a decision table when a choice exists |
| `reference` | doc-reference | One intro sentence, an index table at 8 entries or more, entries in one fixed format, related links at the end |
| `glossary` | doc-reference | Entries in alphabetical order, each a heading `### Term`: a definition in one sentence, the term in the other language, a link |
| `troubleshooting` | doc-howto | Symptom title, applies to, one block for each cause with its fix (or cause, fix, verify), still stuck |
| `whats-new` | doc-changelog | Dated entries, newest first, in the words of the user. The action for the user comes first in its version |
| `changelog` | doc-changelog | Keep a Changelog form, newest first, each version with its date. A breaking change has a label and comes first in its version |
| `api-reference` | generated | Comes from the OpenAPI file. Nobody writes it by hand |
| `about` | doc-manual | Owner, check date, product version, how to report an error. No local paths. Also the Support page of developer docs |
| `faq` | doc-howto | Only with a row `faq_reason` in `style.md`. Each answer links to the page that owns the topic |

SDK pages use the types `how-to` (install, configure) and `reference`. A quickstart is not a tutorial: it stops at the first working call, in about 600 words.

## Front matter

Each page starts with YAML front matter. Write it flat: one `key: value` on each line, with no value on more than one line. Write a list as a comma list on the same line. The fields are the interface with the site: `doc-contract.md` is their source, and the table under this paragraph is a copy of its table. A test keeps the copy the same. Do not rename a field.

Put a value in double quotes when it has `: ` or ` #`, or when it starts with one of the signs `{ } & * ! | > % @` or a backtick. A YAML parser reads such a value as a mapping or a comment, and the site build stops (PC-FM): `title: "Error: 401 Unauthorized"`. Give a field only when it has a real value. Leave out a field with no value, and do not write "onbekend", "nog niet bekend", "unknown", or "TBD" (PC-FM).

| Field | Draft | Ready | Value |
|---|---|---|---|
| `title` | required | required | The title of the page, 60 characters or fewer |
| `description` | required | required | 100 to 160 characters |
| `type` | required | required | One type of "Page types" |
| `owner` | required | required | A person or a team |
| `last_validated` | leave out | required | The date of the G-release answer (YYYY-MM-DD) |
| `audience` | required | required | `end-user` or `developer`, then the role IDs of `plan.md` |
| `status` | required | required | `draft` or `ready` |
| `applies_to` | optional | required for a tutorial, quickstart, how-to, reference, or troubleshooting page | Product version, plan, or platform |
| `search_terms` | required on an end-user page, except start, about, and api-reference | the same | A comma list of the words that a reader types in the search |
| `reader` | optional | optional | `adult` (the default) or `child` |
| `blocked_by` | optional | optional: the release run fails while the decision is open | The ID of an open decision, for example `OPEN-3` |
| `samples_tested` | optional | optional | The CI job that runs the code samples, or `no` |
| `source_commit` | required on a translated page | the same | The commit of the source page |

This is an example for a Dutch task page:

```yaml
---
title: Een project instellen
description: Zo stel je een nieuw project in, met de naam, de leden en de kolommen van het bord, voordat je het eerste item maakt.
type: how-to
owner: Team Docs
audience: end-user
status: draft
applies_to: Planbord 4.2
search_terms: nieuw item, kaart toevoegen, werk op het bord zetten
---
```

The page has no H1 in the body. The site shows `title` as the H1 of the page, so a body H1 gives a second H1 (PC-H1). The first block of the body is the summary box or the summary line.

A new page gets `status: draft`, and the file path is the slug. "Status" in `doc-contract.md` says when a page gets `ready`, and what the site does with a draft.

## Summary box

The summary box is the first block of the body, before any picture. The types `quickstart` and `process` need it. A set in plain Markdown, such as a foreign set, can write it as a blockquote with the same 4 lines: `> **In het kort**`, then `> **Doel:** ...`. PC-SUMMARY accepts both forms, and the site shows both as the box.

- A `how-to` or a `tutorial` gets the box only for a fact that the title and the steps do not give. Example: the task needs a role, an account, or data before the start. A long page is no reason. A box with the need "niets" ("nothing") adds nothing: PC-SUMMARY gives a warning.
- A short task with a clear title starts with the steps. A page for a child has no box.
- When the box is there, PC-SUMMARY checks it. The box has 4 lines with labels that have no pronoun, so they work with "je" and with "u".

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

The types `start` and `explanation` have a summary line instead: one sentence at the top of the body that says what the page gives.

## Headings

These are the H2 headings that PC-PARTS requires, in this order. The backticks are not part of the heading. A heading without a pronoun works with "je" and with "u". The strings are a one-way door, because the checker matches them exactly.

The language of a page comes from the first folder of its path (`nl/` or `en/`). Without such a folder, it is `source_language` of `style.md`.

| Type | Dutch | English |
|---|---|---|
| `tutorial` | `Voorbereiding`, `Volgende stappen` | `Before you start`, `Next steps` |
| `quickstart` | `Authenticatie`, `Eerste aanroep`, `Antwoord`, `Volgende stappen` | `Authentication`, `First request`, `Response`, `Next steps` |
| `how-to` | `Voorbereiding`, `Stappen`, `Controleren of het werkt`, `Terugdraaien`, `Zie ook` | `Before you start`, `Steps`, `Make sure that it works`, `Undo`, `Related` |
| `process` | `Het proces`, `Rollen`, `Taken` | `The process`, `Roles`, `Tasks` |
| `troubleshooting` | `Oorzaak`, `Oplossing`, `Controleren`, `Lukt het nog niet?` | `Cause`, `Fix`, `Verify`, `If you still have a problem` |
| `about` | `Eigenaar en versie`, `Een fout melden` | `Owner and version`, `Report an error` |

- Since dev-docs 2.4.0, the English headings are `Undo` and `If you still have a problem`. An STE reviewer gave the old headings as a finding in each English run (D11 of run 3). The old headings `Roll back` and `Still stuck?` still pass with a warning (PC-PARTS).
- A how-to has the heading `Terugdraaien` or `Undo` only when the steps change data and the reader can undo the change. When the reader cannot undo it, say so in one sentence under `Controleren of het werkt`, and write `undo: none` in the front matter (PC-UNDO).
- `Voorbereiding` (`Before you start`) is there only when the task needs something before the first step. `Eigenaar en versie` (`Owner and version`) is there only when the owner or the version has a real value.
- An optional heading that is there keeps the order of this table.
- A `troubleshooting` page can give one H2 for each cause instead, in the words of the reader, with the fix under it. Then it needs only `Lukt het nog niet?` (`If you still have a problem`) of this table (PC-CAUSE).
- The "when this does not fit" line of a how-to starts with "Past dit niet?" or "If this does not apply". It names the page for the other case. The old English start "When this does not fit:" still passes.
- The roles table of a process page has the columns "Rol, Status, Wat de rol inbrengt" or "Role, Status, What the role does". The old English column "What the role brings" still passes.
- A status in the roles table is "verplicht" or "optioneel" ("required" or "optional"). An optional role says in the third column what it adds. A role that the process does not use has no row (PC-ROLES), because a reader does not need a row that does not apply.
- An end-user tutorial has no number in a heading and no "Clean up" part (PC-PARTS). The steps of the site already have numbers, and a reader of a real household or team has no test data to remove.
- The fix of a troubleshooting page (`Oplossing`, `Fix`) has 2 steps or more, or one step and a link to the steps (PC-DEADEND). A fix of one line ("Zet een nieuw wachtwoord") leaves the reader with no route. When the source does not give the steps, write a `TODO:` in a comment with `blocked_by`: the page then cannot go into a release.
- The other types have free headings. PC-PARTS checks only the summary and that a reference or explanation page has no numbered steps.

These rules of `pagecheck_content.py` add to the table:

- A tutorial starts with the H2 `Wat je leert` (`Wat u leert` with "u", `What you will learn` in English). It is the first H2, before `Voorbereiding`. Under it is a list of 3 to 6 results that start with a verb: "Een bord maken", "Create a board". The reader then knows if the lesson fits, and when the lesson ends (PC-OUTCOMES).
- A tutorial explains each tool that it needs before the first step with the tool. It says what the tool is, and what a plugin or an extension is. `Voorbereiding` gives the install command of each tool, or a link to its install page (PC-TOOL). The jargon test reads a tool that the page does not explain as a `blocks` finding.
- The time of a tutorial stays in `Voorbereiding`. A tutorial for a child has no list of results. The strings of the heading are a one-way door.
- A reference page with 8 entries or more starts with a table of the entries: the name and one line for each entry (PC-REF-INDEX). A reference page ends with `Zie ook` (`Related`) or a link to the next page, so that it is no dead end (PC-END).
- Release notes give the newest version first. Each version has its date in the heading or on the line under it (PC-CL-ORDER). A breaking change has the label `**Breaking:**` (`**Brekende wijziging:**`). It comes first in its version, under `### Action required` (`### Actie nodig`) or as the first item. Only a security part can come before it (PC-CL-BREAK).
- A glossary gives its terms in alphabetical order, in each group or table (PC-GLOSS-ORDER). Two rows that name each other as the word not to use leave the reader with no term (PC-GLOSS-LOOP).
- Each glossary entry is a heading `### Term`, not a table row. The site gives an ID only to a heading, and a link to a term needs that ID. Each page links the first use of each term to its heading (PC-GLOSS-FORM, PC-TERM-FIRST).
- Split a glossary of more than 400 lines before it gets to the cap of 500 lines. Make one page for each letter group (`begrippen/a-k.md`, `begrippen/l-z.md`) or for each topic, and an overview page that links to each part. Change each link to a term to its new page (PC-GLOSS-SIZE).
- With 2 or more versions in `live_versions` of `style.md`, each page has `applies_to`. A new item has the text label "Sinds versie 4.2" ("Since version 4.2"), never "Nieuw" alone and never only a colour (PC-SINCE).

## Pages for a child

A page with `reader: child` is for a child of about 8 to 12 years (level A2). It has this form, so that a child can do the task alone:

- The heading `Stappen` (`Steps`) is the only required heading. The page has no summary box, no `Voorbereiding`, and no `Terugdraaien`.
- 5 steps at most. A step is one sentence of 12 words or fewer, with one action: "Kies **Klaar melden**". Put a condition or a hint in a step of its own, or on one line after the steps (PC-CHILD-STEP, DR-70). Each step has its own screen image directly after the step (PC-CHILD).
- After the last step, one line with the result: "Je ziet een vinkje bij het klusje." Then end each page with the help line: `Lukt het niet? Vraag je ouder: "Wil je mijn klusje nakijken?"` The sentence of the child fits the task of the page (PC-CHILD-END, PC-HELP-SAME).

This is a good page for a child (demo 3, without the image under each step):

```markdown
## Stappen

1. Kies in **Mijn dag** bij je klus **Klus openen**.
2. Vink elke stap af als je hem gedaan hebt.
3. Kies **Klaar**.

Je klus is klaar. Moet je ouder je klus nakijken? Dan staat er **Wacht op controle**.

Lukt het niet? Vraag je ouder: "Wil je me helpen met mijn klus?"
```
- A problem page for a child (`troubleshooting`) has this form too. The title is the problem in the words of the child ("Je krijgt geen munten"). One sentence says what the child sees. Then `Stappen` follows with 2 to 4 steps, and the help line with its sentence (PC-CHILD, PC-DEADEND). It has no `Oorzaak`, `Oplossing`, `Controleren`, or `Lukt het nog niet?`, and no "Dit geldt voor" line, because these words are for adults (PC-CHILD).
- The words follow DR-60 to DR-64 of `doc-rules.md`.

A set with pages for children and pages for adults keeps them apart. The children get their own section in `plan.md` ("Voor kinderen"). A page for a child links only to other pages for children, the start page, and the glossary (PC-READER). A topic that both readers need gets two pages, one for each reader.

## Titles

- A task title is a verb and an object. English uses the bare infinitive: "Create an invoice". Dutch puts the object first and the infinitive last: "Een factuur maken".
- A concept title is a noun phrase: "Statussen van een item". Do not use "Overview" or "Inleiding" alone, because such a title does not tell the reader the topic.
- A troubleshooting title is the symptom in the words of the user, or the exact error text: "Je kunt niet inloggen", "Error: 401 Unauthorized".
- A title has no command, no code, and no name of a product feature. "De wizard /setup doorlopen" becomes "Een project instellen" (PC-TITLE-CODE).
- Use sentence case. In Dutch, only the first word and proper nouns get a capital (PC-CASE).
- A title has 60 characters or fewer (PC-TITLE-CODE, "Titles" in `doc-contract.md`). A navigation label has 30 characters or fewer.
- A child title does not repeat the parent title.
- Siblings in one navigation group have one form: all tasks, or all nouns.

## Slugs and redirects

- The file path is the slug: lower case, ASCII, words joined by `-`, in the source language. Example: `taken/een-project-instellen.md`.
- A translated page has the same path under `en/` or `nl/`, so that the site finds the pair.
- A renamed page keeps its old path in the `old_paths` column of `plan.md`. The site writes a redirect for each old path.
- A link to another page of the set is the path of its `.md` file, relative to the file of the page: `../klusjes/een-klusje-maken.md`. Do not write the route (`../klusjes/een-klusje-maken/`). "Links" in `doc-contract.md` gives the reason (PC-LINK-FORM).

## Call contract

`doc-manual` calls a page skill with a call contract (`set-workflow.md`, step 6). The version of the contract is **2**. A page skill that reads this file with a contract gives the line `Contract: 2` after the checker line. `doc-manual` compares this line with the version in its own copy of this file. A missing line or another number means that the page skill is older than `doc-manual`, so Audit row R2 fails. Then update the plugin, and write the page again.
