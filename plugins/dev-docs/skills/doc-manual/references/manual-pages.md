# Manual pages

This file gives the parts of the profile `manual`. These are the section order, the writer of each page, the pages of `doc-manual`, and the rules of the lessons for a manual. `page-types.md` gives the types, the front matter, and the headings.

## Contents

- Purpose
- Readers
- Section order
- Writers
- Start page
- Process page
- About page
- Cross-cutting subtopics
- Rules with "always" or "never"
- UI labels
- Two languages
- Page content

## Purpose

A person who uses the product can read the manual and do the work. The manual follows the processes and the tasks of the reader, not the structure of the product.

## Readers

Each page has one reader: `adult` (the default) or `child`. Ask in step 3 which readers the product has. A product for a household with children has both.

| Reader | Level | Page form |
|---|---|---|
| `adult` | B1 (`language.md`) | The templates of the page skills, with the optional parts only when they help |
| `child` | A2: short words, 12 words or fewer in a sentence, no abstract terms, no English label | "Pages for a child" in `page-types.md`: 5 steps at most, one action and one screen image for each step. A problem page has the child form, with no "Oorzaak" or "Oplossing" |

Keep the pages of each reader apart, so that a reader stays on their own path:

- Give the pages for children their own section, "Voor kinderen" ("For children"), after "Aan de slag". Set `reader` to `child` in `plan.md` and in the front matter. A section has pages for one reader only (PC-PLAN-READER).
- A task that both readers do gets one page for each reader. The adult page says what the parent sees. The child page says only what the child does.
- A page for a child links only to pages for children, the start page, and the glossary (PC-READER).
- Make a question set for each reader in `task-test.md`.
- Give each child task its own page, for example "Een foto van je klus sturen" and "Je punten bekijken". A screen, a button, or a state of its own in the product makes a task, not a sub-step. Give each "kan niet" state of a child its own problem page ("Je kunt geen extra klus pakken"). Demo 3 had 11 child pages and demo 4 had 9. The owner liked the texts of demo 3 more. Done when each child screen of the product has a page or an `OPEN-n` row in `plan.md`.

## Section order

Use this order. The process comes first, then the tasks (lesson 3). Leave out a section without content.

| No | Dutch | English | Content |
|---|---|---|---|
| 1 | Start | Start here | Start page: one card for each audience, one line about the product |
| 2 | Zo werkt het | How it works | One map page with the whole first, then the parts |
| 3 | Aan de slag | Get started | One tutorial, one path, to the first result |
| 3a | Voor kinderen | For children | Only with pages for a child: the tasks and the problems of a child |
| 4 | <Proces> (one for each process) | <Process> | One process page with its roles table, then the tasks of that process |
| 5 | Taken | Tasks | The tasks that no process owns, or that more processes share |
| 6 | Beheer | Administration | Only when the product has administrators |
| 7 | Naslag | Reference | Settings, statuses, Begrippen (Glossary) |
| 8 | Problemen oplossen | Troubleshooting | One page for each symptom |
| 9 | Wat is er nieuw | What is new | The changes in the words of the user |
| 10 | Over deze handleiding | About this manual | Owner, check date, version, how to report an error |

Give section 5 a name in the terms of the product: no "Taken" when the Terms table bans "taken" (PC-PLAN-SECTION). A product without processes has no process sections. Then "Taken" has all tasks, grouped by goal.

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
| Settings, statuses, roles | `reference` | `doc-reference`. A list of values (statuses, roles) is one value list (DR-57) |
| Glossary | `glossary` | `doc-reference` |
| How it works | `explanation` | `doc-explanation` |
| What is new | `whats-new` | `doc-changelog` |

Write a FAQ page only when `faq_reason` in `style.md` has a value. Each FAQ answer links to the page that owns the topic.

## Page content

The owner liked the texts of demo 3 more than those of demo 4, with the same page forms. The difference was in the content:

- **The rule and its reason.** Fill the table "Domain rules" of `style.md` from the product code, with one rule or more for each process step. Demo 3 had 14 rules and demo 4 had 6. Put each rule with "alleen" or "nooit" ("only", "never") on the explanation page. Put it also on the task page that it limits: "Alleen een ouder kijkt een klus na. Een kind keurt nooit een klus goed."
- **The first line of a task page.** It gives the condition or the rule of the task, with an example. Demo 3 has: "Bij een klus met nakijken krijgt het kind de punten pas als een ouder de klus goedkeurt". A large public docs site gives the same advice: give the context first. Do not open with a line that fits every page, such as "Dit geldt voor: Household in de browser". The about page says that once (DR-68, PC-REPEAT).
- **Take the reader along.** Talk to the reader with "je" (or "u"), give the why before the how, and lead from part to part. A section ends with a line that leads to the next part or the next page. The text reviewer checks this, because no script can.
- **Overview before detail.** On a reference page, explain the parts first: each role with its goal, each status with its meaning. Then give the matrix that combines them, for example the roles for each work process (DR-71, PC-ORDER).
- **One idea in a sentence, one action in a step.** Put the result under the steps, not in a step.
- **The end of a task.** A result line ("Je klus is klaar."), then the route when it does not work. IEC/IEEE 82079-1 asks for completion information after each procedure.
- **Problem pages.** A symptom title in the words of the reader, and 4 items or fewer under "Lukt het nog niet?" (DR-69, PC-STILL). Keep the causes that the code gives (a lock after 5 wrong tries, an invitation that expired).
- **One block for each cause.** Give each cause its own H2 in the words of the reader, with the steps of its fix under it. Example: "## De klus wacht op nakijken". Put the most likely cause first (Microsoft Learn, Apple Support). In run 2, the same four headings were under `Oorzaak` and again under `Oplossing`, so the table of contents showed each cause twice (review C). The old form with `Oorzaak` and `Oplossing` still passes, but not with the same heading twice (PC-CAUSE).
- **The fix that helps most, first.** The summary line of a problem page gives the fix that helps most, as an action ("Meestal wacht de klus op jou: keur hem goed."). Give the steps on the page itself, not only as a link. In run 1, a parent on a phone saw four causes and no step (review B).
- **States that stop the work.** A state where the reader cannot go on gets a short problem page. Examples are an ended subscription or trial, no access, and a household that is not active, also while the owner question is open. The parts, in order: what still works, what stops, until when, how to continue, what happens to the data, the help route (R3-10). Put the words of the reader in the title and in `search_terms` ("abonnement verlopen"). An OPEN-n row removed the subscription, so the task "my trial ended" failed in three runs (review B, now PC-COVER-BLOCK).
- **No promise of later content.** Never write "komt later", "volgt later", or "Schermbeeld volgt" on a reader page. Give the route that works now, or leave the sentence out (PC-PROMISE). A visible promise is worse than nothing (review B, run 2).
- **A way back.** A task page for an adult ends with the way to undo or change the result: "Per ongeluk goedgekeurd? Kies **Afkeuren** ..." or a heading `Terugdraaien`. When nothing can be undone, say so, and write `undo: none` in the front matter (PC-UNDO). Demo 3 had this line on its task pages, and the reviewers missed it in runs 1 and 2.
- **A short title.** A title has 65 characters or fewer, because search results and tabs cut a longer title (PC-TITLE-LEN).
- **A description of its own.** The description says what is special about the page. A closing sentence of a template on more than 3 pages ("Zo zie je ...") gives a warning (PC-DESC-SAME). In run 3, 54 of 69 descriptions ended so (review A).
- **The first sentence is for the task.** Start with the task, the rule, or the answer. Write "Een klus is werk in huis ...", not "Deze pagina geeft eerst het geheel" (PC-META).
- **"In het kort" on a parent task.** Some task pages for an adult have 5 steps or more, or a condition before the start. Such a page begins with the summary box "In het kort" of `page-types.md`. Demo 3 had it on 8 pages, run 1 on none, and the text reviewer missed it.
- **Choices inside a step.** When the reader picks one of 2 or 3 ways, give them as a list under the step: "- Kies **Goedkeuren** als het deel goed is." Each line starts with the action and ends with its condition (demo 3).
- **Words for a child.** Explain a hard word in the sentence where it first comes: "Je ouder kijkt je klus na. Dat betekent: je ouder kijkt of het goed is." A link to the glossary goes to the term itself: `begrippen.md#nakijken` (PC-TERM-LINK, WCAG 3.1.3).
- **Questions and steps for a child.** Ask a question to a child without a negated must: "Kijkt je ouder je klus na?", not "Moet je ouder je klus niet nakijken?" (PC-CHILD-NEG). Give one action in each child step: "Typ je naam" and "Kies **Opslaan**" are two steps (PC-CHILD-STEP).
- **The glossary.** Give each term of the Terms table with `explain = yes` its own heading (`### Klus`), because the site gives an ID only to a heading. Add each product word that the pages use, for example "klus" and "punten". Demo 3 had 17 terms and run 1 had 8.
- **The screen of a step.** The screen under a step shows the button or the field that the step names. The alt text names it too (PC-SHOT-LABEL). When no screen shows it, leave the image out and keep the text step. A wrong screen is worse than none: use a screen only when it helps the reader find a small or hidden part.
- **The menu of the app.** The first step that opens a menu of the app says where the menu is: "Kies links in het menu **Taken**." The words of the app and the words of the manual can differ ("Taken" in the app, "Klussen" in the manual). Then say once which is which (review B, run 1).

## Start page

The start page is `index.md` in phase 1, with a list of links. `doc-site` makes it `index.mdx` with cards.

- The `title` is the product name and "handleiding" or "manual". The body starts with one summary line about the product.
- One hero image (PC-SHOT): a screen of the product (`screenshot` or `mockup`), or an illustration with an empty alt text. An illustration has no sign that carries meaning. `image-rules.md` says how to make it.
- The heading "Wat wil je doen?" ("Wat wilt u doen?" with `u`, "What do you want to do?" in English).
- One group for each audience, 6 or fewer, for example "Voor ouders" and "Voor kinderen". Each group gives 3 to 6 tasks as links, in the words of the questions of `task-test.md`, with one problem link ("Lukt iets niet?"). A product with one audience gets one group for each top task.
- A link to the help route: the contact of `style.md`.
- After "Waar begin je?" or "Wat wil je doen?", one H2 for each main topic. Each has a summary of 2 or 3 sentences and a link "Lees verder over ..." to the topic (PC-START-TOPIC). `doc-site` shows these parts under the cards, in two columns from 800 px, and leaves out its list of all topics.
- Give 3 to 6 main topics (PC-START-TOPIC). A topic that an audience card already shows (for example "Voor kinderen") gets no H2 of its own. Reference, "about", and problem pages are in the menu: they need no topic. The reason: in run 1, the start page was 4351 px high on a phone, almost twice demo 3b (review C).

## Process page

One page for each process, before the tasks of the process.

- The summary box of `page-types.md`.
- `## Het proces` (`## The process`): one diagram of the process with a title and a legend (`image-rules.md`), then one or two sentences that tell what it shows. A process page without its diagram fails (PC-PROCESS-IMG).
- `## Rollen` (`## Roles`): the roles table. Give each role that the process uses one row. Leave out a role that the process does not use (DR-49).
- `## Taken` (`## Tasks`): the tasks of the process as links, in the order of the process.
- A link to each subtopic page that the process uses.

This is a roles table. Each cell in a column has the same sentence pattern (lesson 4), and the third column says what the person brings (lesson 2):

```markdown
| Rol | Status | Wat de rol inbrengt |
|---|---|---|
| Productowner | verplicht | Zet de items in de volgorde van de waarde. |
| Tester | optioneel | Toetst de criteria voordat een item klaar is. |
```

The status is "verplicht" or "optioneel" ("required" or "optional"). An optional role says what it adds. Do not make a separate catalogue of roles before the processes, because it assumes that each team has each role.

## About page

`## Eigenaar en versie` (`## Owner and version`) gives the owner, the check date, and the product version. Give each value only when it is real. Without a real value, leave out the value. When the section has no real value, leave out the heading too (DR-49). `## Een fout melden` (`## Report an error`) gives the contact route. The page has no local path and no name of a file in the repository.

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
- Write the `source` and the `status` of each label in `labels.md`. A label from a design file, or a Dutch label that the sources do not give, gets an `OPEN-n` status. Each page that uses it gets that ID in `blocked_by`, so the label blocks the release (DR-48).
- In a Dutch set, give each label without a Dutch source a Dutch proposal in step 3. `doc-ui-text` writes the proposals, and G-plan shows them. The pages use the proposal, so a child never reads an English label (DR-65). The headings use the Dutch name too: "Klaar om na te kijken", not "Ready for review".
- Use the words of the screen for a status or a value, not the name in the code: "Wacht op goedkeuring", not "PendingApproval" (DR-47).
- A Dutch page uses an English word only when the word is in `labels.md`, in `names` of `style.md`, or in the Terms table. Else use the Dutch word: "werk in uitvoering", not "work in progress". The jargon test checks this.
- Put each product name that a page uses, for example Git or GitHub, in `names` of `style.md`.
- Explain an English abbreviation in Dutch words, not with its English form: "WIP-limiet (het grootste aantal items in een kolom)", not "WIP (work in progress)".

## Two languages

The translation rules are DR-30 to DR-35 of `doc-rules.md`. For a manual, the other language uses the labels of its own UI from `labels.md`, not a translation of the source label.

An English page of a Dutch set reads as English, not as a translation. The English review of run 3 found the same faults on many pages:

- End a page for a child with `Still stuck? Ask your parent: "..."`. Ask a question in English word order: "Do you need to send a photo?", not "Must you send a photo?"
- Write "on" or "next to" for a place on the screen, not "at" (Dutch "bij"): "On your chore, select **Done**."
- Give a process page a topic title: "How chores work", not "Work with chores".
- A glossary in English says one time, under its H1, why each entry gives the Dutch word. For example: "The Dutch word is the word on the Dutch screen."
- On a page whose task is to cancel, the cancel steps are in `Steps`. `Undo` tells how to reverse the result of the steps.
- The line "If this does not apply" names the page for another case of the same task. Put a page about another feature under `Related`.
