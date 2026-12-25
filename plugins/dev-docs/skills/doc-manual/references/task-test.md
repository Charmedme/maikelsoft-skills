# Task test

This file gives the task test of a doc set. It has the question set, the run of the proxy agent, and the plan for a test with real readers. An agent finds the gaps first. It does not replace a test with real readers, because the guides for plain language ask for a test with people (DR-27).

## Contents

- The question set
- Coverage
- Synonyms
- The proxy run
- The plan for real readers
- The file

## The question set

Make the question set in step 4, with the plan, because the questions show the pages that the plan needs. Make one set of questions for each audience. An audience is a group of readers with its own group on the start page, for example parents and children.

- **Task questions.** One question for each top task (10 or fewer), in the words of the reader, not in the words of a page title. Write "Mijn collega ziet het item niet. Wat doe ik?", not "Rechten instellen".
- **Problem questions.** 5 or more "why does it not work" questions for each audience: "Waarom krijg ik geen munten?", "Mijn kind kan niet inloggen." Readers open a manual most when something does not work. Take the questions from the support mail, the issues, and the error texts of the product, not only from your own pages. Each problem question needs a page that answers it, mostly a `troubleshooting` page.
- **Process questions.** 2 questions about a process. The answer is on the process page, in the roles table (lesson 3).
- **One gap.** 1 question that the set does not answer. A good result says that the pages do not give the answer.
- **Search words.** Each question except the gap gets search words. These are the words that the reader types in the search, as a comma list: the words of a child, other words, a symptom. Put the same words in `search_terms` of the answer page. Also put the whole question there, in lower case without the question mark ("waarom krijg ik geen munten"), because some readers type the whole question.

`pagecheck.py --plan` checks the question set (PC-TASKS). It checks the kinds, 5 problem questions for each audience, and the search words. It also checks that each answer page is in `plan.md`. The page run of the whole set checks that each search finds its answer page (PC-SEARCH). A search finds a page when each word of the search is in the title, the description, `search_terms`, or the text of the page.

PC-SEARCH also runs the whole question, and each search again with each synonym of the Synonyms table. Done when both checks show 0 errors.

This is a question set. Keep the columns exactly, because `pagecheck.py` reads them:

```markdown
## Questions

| id | audience | kind | question | answer_page | answer_step | search |
|---|---|---|---|---|---|---|
| Q1 | ouder | task | Hoe zet ik een klusje klaar? | klusjes/een-klusje-maken.md | 2 | klusje maken, taak toevoegen |
| Q2 | kind | problem | Waarom krijg ik geen munten? | kinderen/geen-munten.md | Oorzaak | munten, punten krijgen |
| Q3 | ouder | process | Wie keurt een klusje goed? | klusjes/index.md | Rollen | goedkeuren |
| Q4 | ouder | gap | Kan ik het bord printen? | none | none | |
```

A gap row has no search words. Each search word must find a page on the site (B16 of `doc-site`), and a gap has no page. `pagecheck.py --plan` refuses search words in a gap row (PC-TASKS), so the conflict shows in step 4, not after the gates.

`kind` is `task`, `problem`, `process`, or `gap`. `answer_page` is a path of `plan.md`, or `none` for a gap. For the profile `developer`, the top tasks are the integration goals: the first call, a webhook, a retry after an error. The problem questions come from the error catalogue. In a developer set, `pagecheck.py` checks the question set only when `task-test.md` exists.

## Coverage

The questions come from the same agent as the plan, so a feature that the plan forgets has no question either. Map the source to the plan in step 4, before the questions:

1. List each feature of the source, in the words of the source. A feature is a section of the requirements, a screen, a setting, a role, or a status.
2. Give each feature the page of `plan.md` that explains it. Or give the `OPEN-n` row of `style.md` that says why no page exists yet. An example is a screen that the design does not have.
3. Write the Coverage table. `pagecheck.py --plan` fails on a feature with no page and no `OPEN-n` row (PC-COVER).
4. Never remove a row of an earlier plan. When the plan drops the page of a feature, give the row an `OPEN-n` row with the reason. The plan run compares the table with the last commit, and fails on a feature that left it (PC-COVER). A product with a subscription keeps its subscription, its trial, and the state "the work stops" in the table.
5. Give a page to each feature where the work of the reader stops. Examples are a subscription, a trial, a payment, an account that is not active, and no access. An `OPEN-n` row alone is not sufficient for such a feature (PC-COVER-BLOCK). Give it also a problem question in the words of the reader: "Mijn proefperiode is voorbij. Wat nu?" A section of a page can be that page: write the page with the anchor of the section (`howto/harde-checks.md#wat-je-abonnement-moet-kunnen`). PC-COVER-BLOCK finds the feature by a word such as "abonnement". So a condition of a plan also needs its page or section. The check skips "geblokkeerd" on an item, a card, or a column: that is a state of the work. It also skips a label of `labels.md`, because that is a word of the screen. When the check is still wrong, add the column `blocks` with `no` to the row.

```markdown
## Coverage

| feature | source | page | open |
|---|---|---|---|
| Een klusje elke week laten terugkomen | functional-requirements.md 2.4 | klusjes/een-klusje-maken.md | |
| De rechten van een kind instellen | functional-requirements.md 3.2 | kinderen-instellen/rechten.md | |
| Het abonnement betalen | functional-requirements.md 5.1 | | OPEN-7 |
```

## Synonyms

Readers search with their own words, not with the words of the product. Write one row for each word of the pages that a reader can say in another way. Take the other words from the support mail, the questions, and the words of a child.

Also take the old words of the product and of earlier docs, for example "klusje" for "klus". Readers type them for a long time. `pagecheck.py --plan` needs the table (PC-SEARCH). The page run searches each question again with each synonym, so put each synonym in `search_terms` of the answer page.

```markdown
## Synonyms

| word | synonyms |
|---|---|
| goedkeuren | controleren, nakijken |
| punten | munten, sterren |
| herhalen | elke week, wekelijks, terugkomen |
```

A site with more languages gets the other words of each language. Add the column `lang` and give the language code on the rows of a second language, for example `| chore | task, job | en |`. A row without `lang` is in the source language.

## The proxy run

1. Start one fresh agent with the brief of the task test proxy in `gates.md`. Give it the pages (or the built site) and the questions, without the answer columns.
2. Compare each answer with the answer columns. A question fails when the answer is missing or wrong, or when the pages do not give it.
3. For each failed question, fix the page, the title, the search words, or the link that the reader needs. Then run the proxy again, with a new agent.
4. Stop after run 2. List each question that still fails in the report, with the fix that you propose.
5. Write the verdict in the Reviewers table of `verify.md`: `pass` when each question passes, and the number of failed questions. Done when the row exists.

## The plan for real readers

Write the plan in the same file, after the question set. The plan is for the owner. The skill does not run it.

- **Readers.** 5 readers for each audience, who did not see the product before, or who use it now.
- **Tasks.** The questions of the question set, read to the reader as a task, in the language of the reader.
- **Method.** The reader thinks aloud and uses the site or the pages, without help. The test leader notes the page that the reader opens first, the time, and the place where the reader stops.
- **Success.** A task passes when the reader finds the correct step without help. Write the number of passed tasks for each question.
- **After the test.** Change the pages for each task that 2 or more readers fail. Then run the proxy again.
- **Two languages.** Test each language with readers of that language.

## The file

Write the question set, the Coverage table, the Synonyms table, the proxy result, and the plan in `docs/_meta/<set>/task-test.md`. The file passes doccheck. Give the path in the report, and say that the test with real readers is open until the owner runs it.
