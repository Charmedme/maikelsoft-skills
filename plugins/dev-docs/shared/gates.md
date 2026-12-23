# Gates and reviewers

This file gives the fixed gate questions for the human and the briefs of the fresh reviewers. `doc-manual` and `doc-site` use them.

## Gates

A gate is a stop where the human approves the work. Each gate asks one fixed question that names the scope. Use the question of the page language, and fill in the parts in angle brackets.

| Gate | Skill | Dutch question | English question |
|---|---|---|---|
| G-plan | doc-manual | "Keur je het plan goed: de <n> pagina's in `plan.md` en de keuzes in `style.md`? Antwoord ja of nee, of geef de wijzigingen." | "Do you approve the plan: the <n> pages in `plan.md` and the decisions in `style.md`? Answer yes or no, or give the changes." |
| G-design | doc-site | "Keur je het ontwerp van de preview goed: de screenshots op 390, 820 en 1440 px, licht en donker, met de scores? Na ja ligt het ontwerp vast." | "Do you approve the design of the preview: the screenshots at 390, 820, and 1440 px, light and dark, with the scores? After yes, the design is frozen." |
| G-install | doc-site | "Mag ik `npm install` draaien in <folder>? Het installeert <n> pakketten met vaste versies." | "Can I run `npm install` in <folder>? It installs <n> packages with exact versions." |
| G-upgrade | doc-site | "Mag ik <package> van <old> naar <new> zetten? De release notes staan in het rapport." | "Can I upgrade <package> from <old> to <new>? The release notes are in the report." |
| G-release | doc-manual | "Keur je de inhoud van <scope> op <preview of commit> goed voor release? Antwoord ja of nee." | "Do you approve the content of <scope> on <preview URL or commit> for release? Answer yes or no." |

The question is in a formal form ("u") when `pronoun` in `style.md` is `u`: "Keurt u het plan goed: ...". The human sees the question in a chat, not on a page, so you can adapt the pronoun.

### Answers

- An answer is yes, no, or a list of changes. Praise ("mooi", "great", "looks good") is not an answer. Ask the question again.
- After changes, do the changes and ask the same question again.
- A yes counts only for the question that you asked last, with its scope.
- Write each answer as a row in `approvals.md`: the date, the gate, the scope, the words of the human, and the reference. The reference is the commit or the preview URL. Copy the words exactly.
- Stop after the question. Do not do the next step before the answer, because each gate comes before a cost or a release.

### When nobody can answer

Nobody can answer a gate when the task says so, or when a schedule or a headless run started the skill. A human who is quiet in the conversation can still answer: end your turn with the question.

1. Write the G-plan row with the words `open`.
2. Continue with the pages. Each page keeps `status: draft`, so that the preview shows the page and the release build refuses it.
3. Stop before G-release. Do not run `npm install` or an upgrade.
4. List each open gate in the report.

Never write a yes that the human did not give. `pagecheck.py --release` fails on a G-plan or G-release row with the words `open` (PC-APPROVE).

## Reviewers

A fresh reviewer is a sub-agent that did not write the text. Start each reviewer as its own agent with the `Agent` tool. A review that the writer does itself does not count, because the writer cannot read as a new reader. Give the reviewer only the input of its row. Run at most 2 reviewers at the same time.

Save the reply of each reviewer in `docs/_meta/<set>/reviews/<reviewer>.md`, with the reviewer name in lower case and with hyphens (`jargon-test.md`). In Review mode, save it in a temporary folder outside the repository, because Review mode changes no file. Then write the verdict in the Reviewers table of `verify.md`.

| Reviewer | Input | Fixed question |
|---|---|---|
| Blind symbol test | One image, with no caption and no page | "Name each object and each sign in this image. Say what each sign means." |
| Jargon test | One page and the audience line | "List each word that a <audience> who is new to the product does not know." |
| Parallel form | The pages | "List each table column and each list where the items do not follow one sentence pattern." |
| Rule cases | The output of `pagecheck.py --list-absolutes` and the pages | "Name each rule that says always or never. Give the case where another action fits, or say that the page gives it." |
| Task test proxy | The built site or the pages, and the question set | "Answer each question from these pages only. Give the page and the step." |
| Source verifier | `facts.md` and each page with a fact marker | "Fetch each URL. Write SUPPORTED, WRONG, or NO SOURCE for each fact in `verify.md`, with the quote and the fetch date." |
| Domain rules | The Domain rules table of `style.md` and the pages | "Does an example, a step, or a table break a domain rule? Give the rule ID and the line." |
| Procedure check | The how-to pages | "Name each step that another person than the reader does. Give the line." |

Select the reviewers by the work:

- Each set: jargon test, parallel form, rule cases, and domain rules.
- Each set with how-to pages: procedure check.
- Each informative image with signs: blind symbol test.
- Each set with a fact marker: source verifier.
- Each set with top tasks: task test proxy.

### The brief

Give each reviewer this brief, with the parts of its row:

```text
You are a fresh reviewer. You did not write this text.
Input: <the input of the row, as paths or as text>.
Question: <the fixed question>.
Use only the input. Do not change a file, except verify.md when the question says so.
Report: the verdict (pass or fail), then each finding as: location, problem, fix.
```

### Verdicts

- A reviewer row in `verify.md` has the verdict `pass` or `fail`, and the number of findings.
- A blind symbol test fails when the reviewer cannot name a sign or gives a wrong meaning. Add a legend or change the sign. A pass is only a filter: the human still reviews the image.
- The task test proxy fails when it cannot answer a question, or gives the wrong page. The proxy does not replace a test with real readers.
- The source verifier writes one row for each fact in the Facts table of `verify.md`.
- Fix each finding, or list it in the report with the reason to keep the text.
