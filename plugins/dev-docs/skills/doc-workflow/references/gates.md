# Gates and reviewers

This file gives the fixed gate questions for the human and the briefs of the fresh reviewers. `doc-manual` and `doc-site` use them.

## Contents

- Gates: Answers, When nobody can answer
- Reviewers: Batches of 2, The brief, The blind symbol test brief, Verdicts

## Gates

A gate is a stop where the human approves the work. Each gate asks one fixed question that names the scope. Use the question of the page language, and fill in the parts in angle brackets.

| Gate | Skill | Dutch question | English question |
|---|---|---|---|
| G-plan | doc-manual | "Keur je het plan goed? Het plan bestaat uit de <n> pagina's in `plan.md`, de keuzes in `style.md` en de Nederlandse labels in `labels.md`. Antwoord ja of nee, of geef de wijzigingen." | "Do you approve the plan? The plan has the <n> pages in `plan.md`, the decisions in `style.md`, and the Dutch labels in `labels.md`. Answer yes or no, or give the changes." |
| G-contact | doc-manual | "Mag <adres of nummer> op de openbare site staan? Het is een contactgegeven van een persoon. Antwoord ja of nee." | "Can <address or number> show on the public site? It is the contact data of a person. Answer yes or no." |
| G-design | doc-site | "Keur je het ontwerp van de preview goed? Je ziet de screenshots op 390, 820 en 1440 px, licht en donker, met de scores. Na ja ligt het ontwerp vast." | "Do you approve the design of the preview? You see the screenshots at 390, 820, and 1440 px, light and dark, with the scores. After yes, the design is frozen." |
| G-install | doc-site | "Mag ik `npm install` draaien in <folder>? Het installeert <n> pakketten met vaste versies. Met hun afhankelijkheden zijn het er ongeveer <total>." | "Can I run `npm install` in <folder>? It installs <n> packages with exact versions. With their dependencies, it installs about <total> packages." |
| G-upgrade | doc-site | "Mag ik <package> van <old> naar <new> zetten? De release notes staan in het rapport." | "Can I upgrade <package> from <old> to <new>? The release notes are in the report." |
| G-release | doc-manual | "Keur je de inhoud van <scope> op <preview of commit> goed voor release? Antwoord ja of nee." | "Do you approve the content of <scope> on <preview URL or commit> for release? Answer yes or no." |

With more languages in `languages` of `style.md`, add one sentence to the G-plan question, before "Antwoord ja of nee". Without a scope of the owner, it is "Elke pagina komt ook in het <taal>." or "Each page also comes in <language>." A smaller scope comes only from the owner, in the words of the owner. Write it in the column `translate` of `plan.md`, with `no` for a page that stays in the source language. Then the sentence names the number of pages.

Never propose a smaller scope to save work. A reader of the other language who follows a link then lands on a page in another language (run 3: 17 of 50 pages).

G-contact is part of G-plan. Ask it once for each e-mail address and each phone number that a page will show, for example the contact of `style.md`. The check cannot tell a person from a team, so the owner decides for each address. Write one row for each address, with the address in `scope`. A page shows the address only after a yes (PC-CONTACT, DR-66). An address with `example.com` is example data, not contact data.

Each question has sentences of 20 words or fewer, also after you fill it in. So you can copy it into `approvals.md` as plain text, and the file passes doccheck.

The question is in a formal form ("u") when `pronoun` in `style.md` is `u`: "Keurt u het plan goed: ...". The human sees the question in a chat, not on a page, so you can adapt the pronoun.

### Answers

- An answer is yes, no, or a list of changes. Praise ("mooi", "great", "looks good") is not an answer. Ask the question again.
- After changes, do the changes and ask the same question again.
- A yes counts only for the question that you asked last, with its scope.
- Write each answer as a row in `approvals.md`: the date, the gate, the scope, the words of the human, and the reference. The reference is the commit or the preview URL. Copy the words exactly.
- Stop after the question. Do not do the next step before the answer, because each gate comes before a cost or a release.

### When nobody can answer

Nobody can answer a gate when the task says so, or when a schedule or a headless run started the skill. A human who is quiet in the conversation can still answer: end your turn with the question.

1. Write the G-plan row and each G-contact row with the words `open`. A page then shows no contact data: it names the route in words.
2. Continue with the pages. Each page keeps `status: draft`, so that the preview shows the page and the release build refuses it.
3. Stop before G-release. Do not run `npm install` or an upgrade.
4. List each open gate in the report.

Never write a yes that the human did not give. `pagecheck.py --release` fails on a G-plan or G-release row with the words `open` (PC-APPROVE).

## Reviewers

A fresh reviewer is a sub-agent that did not write the text. Start each reviewer as its own agent with the `Agent` tool. A review that the writer does itself does not count, because the writer cannot read as a new reader. Give the reviewer only the input of its row. Run at most 2 reviewers at the same time: "Batches of 2" gives the method.

### Batches of 2

At most 2 reviewer agents run at the same time, in the whole run. This limit also counts the reviewers of `doc-site`. Start the reviewers in batches:

1. Start 2 reviewers at most: one `Agent` call for each, in one message.
2. Wait for both replies. A foreground `Agent` call returns with the reply. A call can also return at once with a launch receipt (a background agent). Then wait for the completion notice of each agent of the batch.
3. Save both replies, and write their verdicts. Then start the next batch.

Never start a third reviewer before a reply of the batch is back. Do not start reviewers in a loop or a script that does not wait for each reply. Such a loop starts all agents at the same time.

Save the reply of each reviewer in `docs/_meta/<set>/reviews/<reviewer>.md`, with the reviewer name in lower case and with hyphens (`jargon-test.md`). In Review mode, save it in a temporary folder outside the repository, because Review mode changes no file. Then write the verdict in the Reviewers table of `verify.md`.

| Reviewer | Input | Fixed question |
|---|---|---|
| Blind symbol test | One image as a PNG file, or a batch of 8 images at most of one group, with no caption and no page. Render an SVG to PNG first (a Playwright screenshot of the file), because a reviewer cannot always render an SVG. "The blind symbol test brief" gives the names | "Name each object and each sign in this image. Say what each sign means. Judge each image on its own." |
| Jargon test | One page, or a batch of 8 pages at most, the audience line (`audience_line` of `style.md`), and the glossary page | "List each word that a <audience> who is new to the product does not know. Is the word explained on the page, or linked to the glossary at its first use? Give each word a severity: blocks, slows, or nit. Give a verdict for each page." |
| Count and claim | The pages, and the PNG of each image of these pages | "List each number word and each claim about all items ('vijf delen', 'elke kolom heeft een limiet'). Compare it with the list, the table, or the image that it names. Give each claim that does not match." |
| Parallel form | The pages | "List each table column and each list where the items do not follow one sentence pattern." |
| Rule cases | The output of `pagecheck.py --list-absolutes` and the pages | "Name each rule that says always or never. Give the case where another action fits, or say that the page gives it." |
| Task test proxy | The built site or the pages, and the questions without the answer columns | "Answer each question from these pages only. First search with the words of the question, then use the navigation. Give the search words, the page, and the step." |
| Source verifier | `facts.md` and each page with a fact marker | "Fetch each URL. Write SUPPORTED, WRONG, or NO SOURCE for each fact in `verify.md`, with the quote and the fetch date." |
| Domain rules | The Domain rules table of `style.md` and the pages | "Does an example, a step, or a table break a domain rule? Give the rule ID and the line." |
| Procedure check | The how-to pages | "Name each step that another person than the reader does. Give the line." |
| Translation review | A batch of 8 translated pages at most, each with its source page. Also `language.md`, the labels of the language in `labels.md`, the Terms table, and the fixed headings of `page-types.md` | "For each page, give each sentence that breaks a rule of `language.md`, with the rule. Give each meaning that differs from the source, and each text in the source language. Give each UI label or term that is not in the labels or the Terms table. Give each link to a page in the source language. A fault that the source page has too is a source finding. Give a verdict for each page." |

Select the reviewers by the work:

- Each set: jargon test, parallel form, rule cases, domain rules, and count and claim. A set with pages for children gets a second jargon test with the audience line "kind van 8 tot 12 jaar" on those pages. Its name is "Jargon test kind", and its reply file is `jargon-test-kind.md`.
- Each set with how-to pages: procedure check.
- Each informative image with signs: blind symbol test.
- Each set with a fact marker: source verifier.
- Each set with top tasks: task test proxy.
- Each other language of `languages`: translation review, on each translated page. Its reply file is `translation-review-<lang>.md`.

### The brief

Give each reviewer this brief, with the parts of its row:

```text
You are a fresh reviewer. You did not write this text.
Input: <the input of the row, as paths or as text>.
Question: <the fixed question>.
Use only the input. Do not change a file, except verify.md when the question says so.
Report: the verdict (pass or fail), then each finding as: location, problem, fix.
```

### The blind symbol test brief

A file name can tell the meaning of an image, for example `rol-product-owner.png`. So the brief itself gives each image a neutral name. Do this in the brief, not in a note for the person who starts the agent:

1. Copy each PNG of the batch to a temporary folder outside the repository, as `img-001.png`, `img-002.png`, and so on.
2. Write the map of each neutral name to its file in `docs/_meta/<set>/reviews/blind-map.md`. Do not give this file to the reviewer.
3. Give only the neutral paths in the line `Input` of the brief. Use the map to write each verdict in `images.md`.

Some images explain their signs in the alt text (`legend` `alt` in `images.md`), or in a part of the page such as "Tekens in de beelden" (`legend` `page`). The owner can accept this form instead of a legend on the image. Then give the reviewer the image and that text, and ask: "Name each sign with the help of this text. Say what each sign means." The image passes when the reviewer names each sign correctly with the text.

### Verdicts

- A reviewer row in `verify.md` has the verdict `pass` or `fail`, and the number of findings.
- A blind symbol test fails when the reviewer cannot name a sign or gives a wrong meaning. Add a legend or change the sign. A pass is only a filter: the human still reviews the image. A batch gives one verdict for each image, and `verify.md` gets one row for each batch with the number of images that fail.
- The task test proxy fails when it cannot answer a question, or gives the wrong page. It runs 2 times at most, each time with a new agent. After run 2, list each failed question in the report. The proxy does not replace a test with real readers.
- A jargon test of a batch gives one verdict for each page. Write one row for each batch in `verify.md`, with the number of pages that fail.
- Each jargon finding has a severity. `blocks`: the reader cannot do the task or understand the sentence. `slows`: the reader understands it after a second look, or from the context. `nit`: a better word exists.
- A page fails only for a `blocks` finding. Fix each `slows` finding, or list it with the reason to keep it. Give each `nit` in the report only. Write the counts in `findings` of `verify.md`: `2 blocks, 9 slows, 31 nit`. The reason: a run on a manual of 44 pages gave about 600 findings and a fail on each page. No fix pass could start from that list.
- A word of the glossary without a link at its first use is a fault of the page, not of the word. Give the word a row in the Terms table with `explain` = yes. Then PC-TERMS checks each first use.
- A tutorial that does not explain a tool that it needs gives a `blocks` finding (PC-TOOL). It must say what the tool is, what a plugin is, and how to install the tool.
- For a child, a `slows` finding also fails the page, because a child cannot guess a word from the context.
- The jargon test for a child must pass. A finding about a step without its screen does not fail the page when an `OPEN-n` row of `style.md` names that screen. List it once in the report (demo of run 1, S10). After a fail, fix the words, and run the test again on the changed pages with a new agent. The verdict of the last run goes into `verify.md`. A fail after run 3 blocks G-release: list each word in the report (PC-CHILD in the release runs).
- A translation review fails a page only for the finding types of its question. A fixed heading of `page-types.md` is never a finding. A source finding does not fail the translation: it goes to the source page, and the translation follows the fixed source (PC-TRANS-STALE). Run 3 failed 3 English runs on faults of the Dutch source and on fixed headings, so no run could pass.
- After a fail of a translation review, fix the pages, and run the review again on the changed pages with a new agent. The verdict of the last run goes into `verify.md`. A fail after run 3 blocks G-release: list each finding in the report.
- The source verifier writes one row for each fact in the Facts table of `verify.md`.
- The count and claim reviewer fails when a number or a claim does not match its list, table, or image. `pagecheck.py` finds a number word before a list or a table (PC-COUNT). The reviewer finds the other cases, for example a number that only the image contradicts.
- Fix each finding, or list it in the report with the reason to keep the text.
