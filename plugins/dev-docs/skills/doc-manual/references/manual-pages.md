# Manual pages

This file gives the parts of the profile `manual`. These are the section order, the writer of each page, the pages of `doc-manual`, and the rules of the lessons for a manual. `page-types.md` gives the types, the front matter, and the headings.

## Contents

- Purpose
- Section order
- Writers
- Start page
- Process page
- About page
- Cross-cutting subtopics
- Rules with "always" or "never"
- UI labels
- Two languages

## Purpose

A person who uses the product can read the manual and do the work. The manual follows the processes and the tasks of the reader, not the structure of the product.

## Section order

Use this order. The process comes first, then the tasks (lesson 3). Leave out a section without content.

| No | Dutch | English | Content |
|---|---|---|---|
| 1 | Start | Start here | Start page: one card for each audience, one line about the product |
| 2 | Zo werkt het | How it works | One map page with the whole first, then the parts |
| 3 | Aan de slag | Get started | One tutorial, one path, to the first result |
| 4 | <Proces> (one for each process) | <Process> | One process page with its roles table, then the tasks of that process |
| 5 | Taken | Tasks | The tasks that no process owns, or that more processes share |
| 6 | Beheer | Administration | Only when the product has administrators |
| 7 | Naslag | Reference | Settings, statuses, Begrippen (Glossary) |
| 8 | Problemen oplossen | Troubleshooting | One page for each symptom |
| 9 | Wat is er nieuw | What is new | The changes in the words of the user |
| 10 | Over deze handleiding | About this manual | Owner, check date, version, how to report an error |

A product without processes has no process sections. Then "Taken" has all tasks, grouped by goal.

## Writers

Each page has one type and the writer of that type.

| Page | Type | Writer |
|---|---|---|
| Start page | `start` | `doc-manual` |
| Process page | `process` | `doc-manual` |
| About this manual | `about` | `doc-manual` |
| Get started | `tutorial` | `doc-tutorial` |
| Task | `how-to` | `doc-howto` |
| Problem | `troubleshooting` | `doc-howto` |
| Settings, statuses | `reference` | `doc-reference` |
| Glossary | `glossary` | `doc-reference` |
| How it works | `explanation` | `doc-explanation` |
| What is new | `whats-new` | `doc-changelog` |

Write a FAQ page only when `faq_reason` in `style.md` has a value. Each FAQ answer links to the page that owns the topic.

## Start page

The start page is `index.md` in phase 1, with a list of links. `doc-site` makes it `index.mdx` with cards.

- The H1 is the product name and "handleiding" or "manual". Under it, one summary line about the product.
- The heading "Waar begin je?" ("Waar begint u?" with `u`, "Where do you start?" in English).
- One group for each audience or role, 6 or fewer. Each group gives 3 top tasks as links. A product with one audience gets one group for each top task.
- A link to the help route: the contact of `style.md`.
- One decorative picture at most, with an empty alt text. It has no sign that carries meaning.

## Process page

One page for each process, before the tasks of the process.

- The summary box of `page-types.md`.
- `## Het proces` (`## The process`): one diagram of the process with a title and a legend (`image-rules.md`), then one or two sentences that tell what it shows.
- `## Rollen` (`## Roles`): the roles table. Give each role of the product one row, also a role that the process does not use.
- `## Taken` (`## Tasks`): the tasks of the process as links, in the order of the process.
- A link to each subtopic page that the process uses.

This is a roles table. Each cell in a column has the same sentence pattern (lesson 4), and the third column says what the person brings (lesson 2):

```markdown
| Rol | Status | Wat de rol inbrengt |
|---|---|---|
| Productowner | verplicht | Zet de items in de volgorde van de waarde. |
| Tester | optioneel | Toetst de criteria voordat een item klaar is. |
| Ontwerper | niet van toepassing | Werkt niet aan items van dit proces. |
```

The status is "verplicht", "optioneel", or "niet van toepassing" ("required", "optional", "not applicable"). An optional role says what it adds. Do not make a separate catalogue of roles before the processes, because it assumes that each team has each role.

## About page

`## Eigenaar en versie` (`## Owner and version`) gives the owner, the check date, and the product version. `## Een fout melden` (`## Report an error`) gives the contact route. The page has no local path and no name of a file in the repository.

## Cross-cutting subtopics

A technical subtopic that 2 or more processes use, with 2 or more methods, gets its own section after the processes (lesson 7). An example is Git, with merge, rebase, and squash.

- Write one overview page and one page for each method. Each method page has one diagram.
- Each process page that uses the subtopic links to it, and says which method fits that process.
- Add the subtopic to the Subtopics table of `plan.md`, with `used_by` and `methods`.

## Rules with "always" or "never"

A rule states its condition and the cases where another action fits (lesson 8). Use a decision table for two or more cases. Do not write "always squash" alone. This is an example:

```markdown
| Situatie | Methode |
|---|---|
| Een kleine fix met rommelige commits | Squash merge |
| Een feature met commits die elk een stap tonen | Merge commit |
| Een korte branch, en het team wil een rechte historie | Rebase |
```

## UI labels

- Collect each label from the i18n resource files of the product. When no such files exist, read the screens. Write each label in `labels.md` with its screen.
- In a step, write the label as the product shows it, in bold, with no element word: "Kies **Opslaan**."
- Write a menu path with `menu_separator` of `style.md`: "**Instellingen > Account**".
- Do not change a label in the manual. A label that is not clear goes into the report as a product finding for `doc-ui-text`.
- A Dutch page uses an English word only when the word is in `labels.md`, in `names` of `style.md`, or in the Terms table. Else use the Dutch word: "werk in uitvoering", not "work in progress". The jargon test checks this.
- Put each product name that a page uses, for example Git or GitHub, in `names` of `style.md`.
- Explain an English abbreviation in Dutch words, not with its English form: "WIP-limiet (het grootste aantal items in een kolom)", not "WIP (work in progress)".

## Two languages

The translation rules are DR-30 to DR-35 of `doc-rules.md`. For a manual, the other language uses the labels of its own UI from `labels.md`, not a translation of the source label.
