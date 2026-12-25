# Set workflow

This file gives the frame of a doc set: the folders, the meta files, the call contract, and the detail of each step of `SKILL.md`. Both profiles use it.

## Contents

- Folders
- Meta files
- Step detail
- Review mode
- Foreign set
- When nobody can answer
- Changes after a gate

## Folders

- The meta files are in `docs/_meta/<set>/`, with `<set>` = `manual` or `developer`. No site build reads this folder, because it is outside each content folder.
- The pages go into the content folder of the site when `doc-site` made one: `docs-site/src/content/docs/`. Else they go into `docs/manual/` or `docs/developer/`.
- A set with two languages has the folders `nl/` and `en/` in the content folder. A translated page has the same path in both folders.

## Meta files

The meta files are the one source of the decisions of the set. Write each file from the template in `style-template.md`, with the same headings and columns, because `pagecheck.py` reads them. The text of each meta file passes doccheck. The table cells are data, such as a list of names or an alt text. `pagecheck.py` checks them. So run doccheck without the tables, in the language of the set:

```sh
python3 <skill folder>/scripts/mdxstrip.py --no-tables docs/_meta/<set>/style.md | python3 <skill folder>/scripts/doccheck.py --level standard --lang <source_language>
```

| File | Content | Written in step |
|---|---|---|
| `style.md` | Decisions, terms, domain rules, open decisions, try-it servers | 3 |
| `plan.md` | Pages (with `old_paths`), roles, processes, subtopics | 4 |
| `labels.md` | Profile manual only: each UI label as the product shows it, in each language, with its screen | 2 |
| `facts.md` | One row for each fact about another product, host, or API, with URL, fetch date, and condition | 2, 6 |
| `images.md` | One row for each image, with its signs, legend, review rounds, and verdict | 6 |
| `approvals.md` | One row for each gate answer, with the exact words of the human | 5, 9 |
| `verify.md` | The last verify run: the hashes, the reviewer verdicts, and the fact quotes | 8 |
| `task-test.md` | The question set with the search words, the proxy result, and the plan for a test with real readers | 4, 8 |

## Step detail

### Step 2: collect the facts

- Read the sources of the Inputs table of `SKILL.md`. In Rewrite mode, also read each page and note each fact, link, and heading anchor.
- A fact about another product, host, API, plan, price, or version comes from a live fetch. Memory is not a source, because such facts change and earlier runs had them wrong.
  1. Fetch the page of the vendor with `WebFetch`.
  2. Write a row in `facts.md`: the ID, the fact, the URL, the fetch date, and the condition.
  3. In the page, put the marker after the sentence, on the same line: `<!-- fact:F12 -->`.
  4. When the feature depends on a plan, write the condition in the sentence: "On GitHub Team and higher, ...".
- When you cannot fetch or confirm a fact, write the `TODO:` in an HTML comment on the page (DR-13). Add an `OPEN-n` row to `style.md`, and set `blocked_by: OPEN-n` on the page.

### Step 3: ask once

Put each open decision in one message. Give each decision a number, the recommended answer of `style-template.md`, and the reason in one line. Ask no question of `doc-site`: the site URL, the brand, the host, and public or internal. In a workflow call, `doc-site` asks them in row 5, after G-plan (eval 32: a site question came before the plan). This is an example:

```text
1. Language of the pages: nl and en, source nl (recommended, the UI has both).
2. je or u: je (recommended for a SaaS product).
3. Click verb: nl=kies, en=select (recommended, the product runs on desktop and mobile).
```

Write each answer in the Decisions table of `style.md`. Also ask which readers the product has: adults only, or also children (`manual-pages.md`, "Readers"). Ask for `audience_line`: one line about the reader and what the reader knows. The jargon test uses this line, so that no reviewer guesses the reader. Ask how many versions of the product the set covers at the same time (`live_versions`). Ask if the product runs (`product_runs`), because the answer decides if a design image can go into a release.

Before the message of a Dutch manual, give `doc-ui-text` the labels of `labels.md` with no Dutch label, with their screens. Write each proposal in the `proposal` column. Give all proposals one `OPEN-n` row: "De Nederlandse labels zijn een voorstel". Show them as a table at G-plan:

```text
| Engels (ontwerp) | Voorstel | Scherm |
| Ready for review | Klaar om na te kijken | Klusje |
| Mark as done | Klaar | Klusje |
```

Open decisions get few rows, so that the owner can answer them fast:

- One `OPEN-n` row for all house defaults that nobody confirmed: "De aanbevolen antwoorden van stap 3 zijn niet bevestigd". A house default is a choice of style, for example `ui_verb`, `label_markup`, or `date_format`.
- One `OPEN-n` row for each fact of the product that nobody confirmed. Examples are the labels of a language, the product version, and the contact route. A page that depends on such a fact names the row in `blocked_by`.

### Step 4: plan

- Use the section order of the profile file. Leave out a section without content.
- Give each page one type of `page-types.md`, and the writer of that type. Use the title rules of `page-types.md`.
- Fill the Roles, Processes, and Subtopics tables. A subtopic with 2 or more processes in `used_by` and 2 or more methods gets its own section.
- Set `reader` to `child` for each page for a child, and give those pages their own section.
- Give 3 tutorials or more in a row in one section one `track`, and link each page of the track to the next one. Show the tracks at G-plan. When the owner says no, write `no` in `track` (PC-PLAN-TRACK).
- Write the question set of `task-test.md`, with the search words of the reader. Each problem question needs a page in the plan. `pagecheck.py --plan` checks the plan and the question set together.
- In Rewrite mode, put each old path of a moved page in `old_paths`.

### Step 5: G-plan

Show the section tree with the titles, the number of pages, the decisions of `style.md`, and the open decisions. Then ask the fixed G-plan question of `gates.md`, and stop. Do not commit a page before the G-plan answer, because PC-APPROVE fails on a page whose first commit is before the G-plan date.

### Step 6: write

Call the page skill of each row with the `Skill` tool and this call contract:

```text
Call contract from doc-manual. Contract: 2.
Language: nl. Audience: end-user. Reader: child. Pronoun: je.
Format: Markdown. File: docs/manual/nl/kinderen/een-klusje-afronden.md.
Page type: how-to. Style file: docs/_meta/manual/style.md.
Search terms: klusje klaar, klaar melden, vinkje.
Images: img/klusje-klaar-1.png, img/klusje-klaar-2.png.
Labels: docs/_meta/manual/labels.md (Dutch label, else the proposal).
A control that labels.md does not have: write its label in bold, as the screen shows it.
Facts: <the facts of this page, with the fact IDs>.
```

- The page skill asks no question and does not convert. It writes the page, runs doccheck, and returns the path, the checker line, and the line `Contract: 2`. Keep both lines for the report (Audit row R2). A missing contract line, or another number, means that the installed page skill is older than this skill. Then stop, and tell the human to update the plugin.
- Give the search words of the question set for the page, with the whole question and its synonyms. Also give the screen images that the page needs. Make the images before the call (`image-rules.md`).
- Use this order: reference, how-to, tutorial and quickstart, explanation, changelog, then the pages of `doc-manual`. The pages of `doc-manual` link to the others, so they come last.
- Each page gets `status: draft` and the front matter of `page-types.md`.
- Write the source language first. Write the other language as a rewrite for its readers, with the same terms and examples, and `source_commit` in the front matter.

#### More than one language

A set with one language skips this part. With more languages in `languages` of `style.md`:

- Translate only after the source pages pass step 8 (Verify). Then a change of the source does not make a translation stale at once.
- A translated page has the path of its source page under its language folder (`en/taken/een-klus-maken.md`). Its `source_commit` is the commit of the source page that it translates. Its `status` is its own state: `draft` until its own review passes.
- Use the labels of the language of the page: the column of that language in `labels.md`. A screen image shows the UI in the language of the page, else it has no text that the reader must read.
- Write the source for translation. Use short sentences and one term for one thing, and no idiom. An image has no text that the body does not say too. Write a date with the month in words ("22 december 2026"), or as 2026-12-22 (Microsoft and Google style guides).
- A sentence in another language than the page gets its `lang` (WCAG 3.1.2). A name or a UI label does not need it.
- The page run of `pagecheck.py` finds the state of each translation (`pagecheck_i18n.py`). PC-TRANS-STALE: the source page changed after `source_commit`. A commit with "typo" in its message does not count.
- PC-TRANS-MISSING (an error): a source page has no translation, and the column `translate` of `plan.md` does not leave it out (DR-34). The page run gives it for a language that has pages, the release runs for each language. PC-TRANS-LINK (an error): a translated page links to a page that has no translation. PC-TRANS-SOURCE: a translation has no source page. In the release runs, PC-TRANS-STALE is an error.
- PC-TRANS-FOREIGN finds a line of a translated page that is still in the source language (R3-26). Write the translated start page in `docs/<set>/<lang>/index.md`: the page run checks it, and the site takes its texts.
- Translate each page of the source. Run 3 translated 17 of 50 pages, because the old DR-34 asked only for the start page, the tutorial, and the top tasks. The English site then sent the reader to Dutch pages. A smaller scope comes only from the owner at G-plan (`translate` in `plan.md`).
- The translation review of `gates.md` checks each translated page. A fault that the source page has too goes to the source page first. Then translate the change (D14 of run 2).
- Make each image by `image-rules.md`, and write its row in `images.md`.
- After the pages, run the page run of `pagecheck.py`: PC-LABEL-NEW gives each bold label that has no row in `labels.md`. Give these labels to `doc-ui-text` in one call, with their screens. Add a row for each label, with its proposal and the `OPEN-n` status of the other proposals. Then call the page skill again, so that it puts the proposals on its pages. A bold word that is no label loses its bold. Done when the page run shows no PC-LABEL-NEW.
- Some labels stay English on purpose, such as a column of the board of the tracker (`Backlog`). Give such a label the status `en`, and explain it once on each page that uses it. A bold run-in heading ends with a full stop (`**Het doel.**`), and a callout starts with its bold word (`> **Let op**`). Both are no label.

### Step 7: check

```sh
python3 <skill folder>/scripts/doccheck.py --level standard <page>
python3 <skill folder>/scripts/pagecheck.py --profile <p> --meta docs/_meta/<set> --content <content>
```

For an `.mdx` page, run `python3 <skill folder>/scripts/mdxstrip.py <page.mdx> | python3 <skill folder>/scripts/doccheck.py --level standard` instead of doccheck on the file. A confirmed label of `labels.md` can have words that doccheck refuses, such as "I'll do this now". For each page, then give `mdxstrip.py --labels docs/_meta/<set>/labels.md`: the label is the text of the product, and the writer cannot change it.

`<skill folder>` is the folder of `SKILL.md`. In Rewrite mode, add `--source <old page>` to doccheck, so that no fact, link, or anchor gets lost. Fix each error. Fix each warning, or give the reason to keep it in the report.

### Step 8: verify

- Select the reviewers by the rules in `gates.md`. Start each one with the `Agent` tool and the brief of `gates.md`, 2 at a time at most. Save each reply as `gates.md` says.
- Give each reviewer only the input of its row. A reviewer that sees the plan or this conversation reads as a writer, not as a new reader.
- Run the source verifier also when a page names another product of `names` in `style.md`. Then ask it also to list each sentence about another product without a fact marker, because PC-FACT finds only the marked facts.
- Run `pagecheck.py --list-absolutes` first, and give its output to the rule cases reviewer.
- Give the jargon test the glossary page and `audience_line` of `style.md`. Use the severity of each finding for the fix pass (`gates.md`, "Verdicts").
- Give the blind symbol test the images in batches of 8 at most, with the neutral names of "The blind symbol test brief" in `gates.md`.
- Write the Run table of `verify.md`: the date, and `style_hash` as the SHA-256 of `style.md`. Add `tokens_hash` only when `tokens_file` in `style.md` has a value. This command gives the hash:

```sh
python3 -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" docs/_meta/<set>/style.md
```

- Write one row for each reviewer in the Reviewers table: the verdict and the number of findings. The source verifier writes the Facts table.
- Before step 9, check that each selected reviewer has its reply file (Audit row R1).
- Fix each finding, then run step 7 again. A fix that changes `style.md` changes its hash: write the new hash.

### Step 9: G-release

Run `pagecheck.py --release --pre` until it shows 0 errors. Ask the fixed G-release question with the scope, and the preview URL of `doc-site` or the commit. After yes, write the G-release row, set `status: ready` on each page of the scope, and run `pagecheck.py --release`.

### Step 10: report

The report has these parts, in this order:

1. The files that changed, with the checker line of each page.
2. The Audit table of `SKILL.md`, with the verdict of each lesson.
3. The reviewer verdicts of `verify.md`, with the path of each reply file.
4. Each fact that the run fetched: the ID, the URL, and the fetch date.
5. The open decisions (`OPEN-n`) and the open gates.
6. The product findings: the unclear UI labels for `doc-ui-text`, and the contract problems for `dev-stack:api-design`. Also each missing OpenAPI description, with its path and a proposed text (DR-56).
7. The line `Next: set up or update the site with doc-site.`

## Review mode

Do steps 1, 2, 7, and 8. Change no file, and ask no gate question. In this mode, the steps have other done-when tests:

- Step 2: each fact has a source, or a finding in the report. Write no row in `facts.md`.
- Step 7: each page has its checker lines in the report. Do not fix. With a `plan.md`, also run `pagecheck.py --plan`: it reads the order of the plan (PC-PLAN-ORDER) and the coverage. It changes no file.
- Step 8: each reviewer ran as its own agent, and has a verdict in the report, not in `verify.md`. Its reply file is in a temporary folder outside the repository.

Give each finding as: location, rule (a PC, DR, or doccheck rule ID, or a lesson number), problem, fix. End with the Audit table.

In the Audit table, the rows 10, 11, R1, and R2 are "not in scope". Review writes no `approvals.md` and no `verify.md`, and no page skill wrote the pages. A reviewer brief without an agent run is "not in scope" for R1 too. `--release --pre` is no Review step. R3 checks that no file changed at all.

## Foreign set

A foreign set is a doc set that this skill did not make. It has other front-matter keys and type values, another start page, and callouts as blockquotes. Often it has no meta folder. `pagecheck.py` reads it in the terms of the contract (`pagecheck_foreign.py`, `foreignset.py`).

**Review of a foreign set.** Run the page run with `--no-meta --summary`. The script builds a default meta in memory and writes no file. That meta gives the language of the pages, a plan row for each page, and an image row for each image. Its `labels.md` is empty. The plan, label, question-set, and release rules are not in scope, and the report says so.

PC-CODE-NAME and PC-CASE know no brand name without `names`: treat each such finding as a question, not a fault.

For the full list of one rule, give `--max-per-rule 20` instead of `--summary`. A key that is missing on 4 pages or more gives one PC-FM finding with the page count.

**The minimal meta folder.** A Review with meta files and the start of a Rewrite use the minimal folder. It has `style.md` with the Decisions `source_language` and `languages`, and `plan.md` with the Pages table. It also has `labels.md`: an empty Labels table is valid. `--write-meta docs/_meta/<set>` writes this first draft from the pages, and keeps each file that exists. Then fill in the rows.

**The mapping.** The run reads a foreign page as follows. A key, a type, a title, or a start page that the run maps gives a PC-FM finding, because a Rewrite writes the contract form.

| Foreign form | Read as | In a Rewrite |
|---|---|---|
| `titel`, `beschrijving`, `eigenaar`, `gecontroleerd`, `doelgroep`, `zoektermen` | `title`, `description`, `owner`, `last_validated`, `audience`, `search_terms` | Rename the key |
| `type: uitleg`, `naslag`, `handleiding`, `les`, `proces`, `begrippen` | `explanation`, `reference`, `how-to`, `tutorial`, `process`, `glossary` | Write the type of the list |
| A type that no map gives | The type of the page in `plan.md`, else no type: PC-FM says which type rules did not run | Give the type |
| No `title`, and an H1 | The H1 is the title, with a warning | Move the H1 to `title` |
| `00-start.md`, `start.md`, `README.md` | The start page, when no `index.md` exists (`--start` chooses another file) | Rename it to `index.md` |
| `> **Let op**`, `> **Tip**`, `> [!NOTE]` | A callout | Keep it, or write `:::caution` |
| `> **In het kort**` with the 4 labelled lines | The summary box | Keep it, or write `:::note[In het kort]` |
| `## Stap voor stap` | `## Stappen`, with a warning | Rename the heading |

A set with other keys or type values gives the map in the Decisions of `style.md`: `fm_map` (`eigenaar=owner, versie=version`) and `type_map` (`uitleg=explanation`). These come before the defaults.

## When nobody can answer

1. Step 3 takes the recommended answers. Write each answer in `style.md`. Add one `OPEN-n` row for the house defaults, and one for each fact of the product.
2. Step 5 writes the G-plan row with the words `open`, and the run continues.
3. The pages stay `status: draft`. The preview shows them, and the release build refuses them.
4. Stop before step 9. List each open gate and each `OPEN-n` row in the report.

## Changes after a gate

- A change to `plan.md` after G-plan that adds, removes, or moves a page needs a new G-plan answer.
- A change to `style.md` after the verify run makes PC-DRIFT fail. Do step 8 again before G-release.
- A change to a page after G-release sets the page back to `status: draft`. Ask G-release again for that page.
