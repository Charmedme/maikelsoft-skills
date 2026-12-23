# Task test

This file gives the task test of a doc set. It has the question set, the run of the proxy agent, and the plan for a test with real readers. An agent finds the gaps first. It does not replace a test with real readers, because the guides for plain language ask for a test with people (DR-27).

## Contents

- The question set
- The proxy run
- The plan for real readers
- The file

## The question set

Make one question set for each audience, from the top tasks of that audience (10 or fewer).

- One question for each top task, in the words of the reader, not in the words of a page title. Write "Mijn collega ziet het item niet. Wat doe ik?", not "Rechten instellen".
- For each question, give the answer: the page and the step.
- Add 2 questions about a process, for example Q2 of the example. The answer is on the process page, in the roles table (lesson 3).
- Add 1 question that the set does not answer. A good result says that the pages do not give the answer.

Done when each top task has a question, and each question has its answer columns.

This is a question set for one audience:

```markdown
| id | audience | question | answer page | answer step |
|---|---|---|---|---|
| Q1 | end-user | Mijn collega ziet het item niet. Wat doe ik? | taken/leden-toevoegen.md | 3 |
| Q2 | end-user | Wie test een item voordat het klaar is? | kanban/index.md | Rollen |
| Q3 | end-user | Kan ik een item naar een ander project verplaatsen? | none | none |
```

For the profile `developer`, the top tasks are the integration goals. Examples are the first call, a webhook, and a retry after an error.

## The proxy run

1. Start one fresh agent with the brief of the task test proxy in `gates.md`. Give it the pages (or the built site) and the questions, without the answer columns.
2. Compare each answer with the answer columns. A question fails when the answer is missing or wrong, or when the pages do not give it.
3. For each failed question, fix the page, the title, or the link that the reader needs. Then run the proxy again, with a new agent.
4. Write the verdict in the Reviewers table of `verify.md`: `pass` when each question passes, and the number of failed questions. Done when the row exists.

## The plan for real readers

Write the plan in the same file, after the question set. The plan is for the owner. The skill does not run it.

- **Readers.** 5 readers for each audience, who did not see the product before, or who use it now.
- **Tasks.** The questions of the question set, read to the reader as a task, in the language of the reader.
- **Method.** The reader thinks aloud and uses the site or the pages, without help. The test leader notes the page that the reader opens first, the time, and the place where the reader stops.
- **Success.** A task passes when the reader finds the correct step without help. Write the number of passed tasks for each question.
- **After the test.** Change the pages for each task that 2 or more readers fail. Then run the proxy again.
- **Two languages.** Test each language with readers of that language.

## The file

Write the question set, the proxy result, and the plan in `docs/_meta/<set>/task-test.md`. The file passes doccheck. Give the path in the report, and say that the test with real readers is open until the owner runs it.
