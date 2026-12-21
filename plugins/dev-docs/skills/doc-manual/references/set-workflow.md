# Set workflow

This file gives the frame of a doc set: the folders, the meta files, the call contract, and the detail of each step of `SKILL.md`. Both profiles use it.

## Contents

- Folders
- Meta files
- Step detail
- Review mode
- When nobody can answer
- Changes after a gate

## Folders

- The meta files are in `docs/_meta/<set>/`, with `<set>` = `manual` or `developer`. No site build reads this folder, because it is outside each content folder.
- The pages go into the content folder of the site when `doc-site` made one: `docs-site/src/content/docs/`. Else they go into `docs/manual/` or `docs/developer/`.
- A set with two languages has the folders `nl/` and `en/` in the content folder. A translated page has the same path in both folders.

## Meta files

The meta files are the one source of the decisions of the set. Write each file from the template in `style-template.md`, with the same headings and columns, because `pagecheck.py` reads them. Each meta file passes doccheck.

| File | Content | Written in step |
|---|---|---|
| `style.md` | Decisions, terms, domain rules, open decisions, try-it servers | 3 |
| `plan.md` | Pages (with `old_paths`), roles, processes, subtopics | 4 |
| `labels.md` | Profile manual only: each UI label as the product shows it, in each language, with its screen | 2 |
| `facts.md` | One row for each fact about another product, host, or API, with URL, fetch date, and condition | 2, 6 |
| `images.md` | One row for each image, with its signs, legend, review rounds, and verdict | 6 |
| `approvals.md` | One row for each gate answer, with the exact words of the human | 5, 9 |
| `verify.md` | The last verify run: the hashes, the reviewer verdicts, and the fact quotes | 8 |
| `task-test.md` | The question set and the plan for a test with real readers | 8 |

## Step detail

### Step 2: collect the facts

- Read the sources of the Inputs table of `SKILL.md`. In Rewrite mode, also read each page and note each fact, link, and heading anchor.
- A fact about another product, host, API, plan, price, or version comes from a live fetch. Memory is not a source, because such facts change and earlier runs had them wrong.
  1. Fetch the page of the vendor with `WebFetch`.
  2. Write a row in `facts.md`: the ID, the fact, the URL, the fetch date, and the condition.
  3. In the page, put the marker after the sentence, on the same line: `<!-- fact:F12 -->`.
  4. When the feature depends on a plan, write the condition in the sentence: "On GitHub Team and higher, ...".
- When you cannot fetch or confirm a fact, write `TODO:` on the page. Add an `OPEN-n` row to `style.md`, and set `blocked_by: OPEN-n` on the page.

### Step 3: ask once

Put each open decision in one message. Give each decision a number, the recommended answer of `style-template.md`, and the reason in one line. This is an example:

```text
1. Language of the pages: nl and en, source nl (recommended, the UI has both).
2. je or u: je (recommended for a SaaS product).
3. Click verb: nl=kies, en=select (recommended, the product runs on desktop and mobile).
```

Write each answer in the Decisions table of `style.md`. A decision that the human leaves open gets one `OPEN-n` row, and nowhere else.

### Step 4: plan

- Use the section order of the profile file. Leave out a section without content.
- Give each page one type of `page-types.md`, and the writer of that type. Use the title rules of `page-types.md`.
- Fill the Roles, Processes, and Subtopics tables. A subtopic with 2 or more processes in `used_by` and 2 or more methods gets its own section.
- In Rewrite mode, put each old path of a moved page in `old_paths`.

### Step 5: G-plan

Show the section tree with the titles, the number of pages, the decisions of `style.md`, and the open decisions. Then ask the fixed G-plan question of `gates.md`, and stop. Do not commit a page before the G-plan answer, because PC-APPROVE fails on a page whose first commit is before the G-plan date.

### Step 6: write

Call the page skill of each row with the `Skill` tool and this call contract:

```text
Call contract from doc-manual.
Language: nl. Audience: end-user. Pronoun: je.
Format: Markdown. File: docs/manual/nl/taken/een-item-maken.md.
Page type: how-to. Style file: docs/_meta/manual/style.md.
Facts: <the facts of this page, with the fact IDs>.
```

- The page skill asks no question and does not convert. It writes the page, runs doccheck, and returns the path and the checker line. Keep each checker line for the report (Audit row R2).
- Use this order: reference, how-to, tutorial and quickstart, explanation, changelog, then the pages of `doc-manual`. The pages of `doc-manual` link to the others, so they come last.
- Each page gets `status: draft` and the front matter of `page-types.md`.
- Write the source language first. Write the other language as a rewrite for its readers, with the same terms and examples, and `source_commit` in the front matter.
- Make each image by `image-rules.md`, and write its row in `images.md`.

### Step 7: check

```sh
python3 <skill folder>/scripts/doccheck.py --level standard <page>
python3 <skill folder>/scripts/pagecheck.py --profile <p> --meta docs/_meta/<set> --content <content>
```

`<skill folder>` is the folder of `SKILL.md`. In Rewrite mode, add `--source <old page>` to doccheck, so that no fact, link, or anchor gets lost. Fix each error. Fix each warning, or give the reason to keep it in the report.

### Step 8: verify

- Select the reviewers by the rules in `gates.md`. Start each one with the `Agent` tool and the brief of `gates.md`, 2 at a time at most. Save each reply as `gates.md` says.
- Give each reviewer only the input of its row. A reviewer that sees the plan or this conversation reads as a writer, not as a new reader.
- Run the source verifier also when a page names another product of `names` in `style.md`. Then ask it also to list each sentence about another product without a fact marker, because PC-FACT finds only the marked facts.
- Run `pagecheck.py --list-absolutes` first, and give its output to the rule cases reviewer.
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
- Step 7: each page has its checker lines in the report. Do not fix.
- Step 8: each reviewer ran as its own agent, and has a verdict in the report, not in `verify.md`. Its reply file is in a temporary folder outside the repository.

Give each finding as: location, rule (a PC, DR, or doccheck rule ID, or a lesson number), problem, fix. End with the Audit table.

## When nobody can answer

1. Step 3 takes the recommended answers. Write each answer in `style.md`, and add an `OPEN-n` row for each one.
2. Step 5 writes the G-plan row with the words `open`, and the run continues.
3. The pages stay `status: draft`. The preview shows them, and the release build refuses them.
4. Stop before step 9. List each open gate and each `OPEN-n` row in the report.

## Changes after a gate

- A change to `plan.md` after G-plan that adds, removes, or moves a page needs a new G-plan answer.
- A change to `style.md` after the verify run makes PC-DRIFT fail. Do step 8 again before G-release.
- A change to a page after G-release sets the page back to `status: draft`. Ask G-release again for that page.
