# Doc rules

These rules add to `language.md` for pages of a doc set: a user manual, developer docs, and the pages of the page skills. Each rule has an ID, so that a review can cite it. "Check" names the `pagecheck.py` rule or the reviewer of `gates.md` that tests the rule.

Each skill that has this file applies the section "Facts" to each page that it writes, also a single page without a call contract. Read the section "All docs", and then the section of the audience: "End users" for `end-user`, "Developers" for `developer`. The default audience is `developer`. The decisions of a project (pronoun, UI verb, terms, domain rules) are in `docs/_meta/<set>/style.md`. A decision in `style.md` wins over a default in this file.

## Contents

- All docs
- End users
- Developers

## All docs

### UI labels

- **DR-1 Label as on screen.** Write each UI label exactly as the product shows it, in the language of the page. Use the markup of `label_markup` in `style.md` (default bold), with no element word: "Select **Save**", not "Click the **Save** button". Check: PC-LABELS.
- **DR-2 Menu path.** Write a menu path in one form, with the `menu_separator` of `style.md` and spaces: "**Instellingen > Account**".
- **DR-3 UI verb.** Use the UI verb of the page language in `ui_verb` of `style.md`. Check: PC-VERB.
- **DR-4 Labels stay.** Do not change a UI label in the text to make it clear. Report a label that is not clear as a product finding for `doc-ui-text`.

### Titles

- **DR-5 Title rules.** Follow the title rules of `page-types.md`. Check: PC-TITLE-CODE, PC-TITLE-FORM, PC-CASE.

### Terms

- **DR-6 One term for one thing.** Use the terms of the Terms table in `style.md`. Do not use a word from its `banned` column, and do not use a nickname. Check: the jargon test.
- **DR-7 Explain at first use.** On each page, the first use of a term with `explain` = yes links to the glossary. Or the same line explains the term: "**Three amigos**: a meeting of three roles". Check: PC-TERMS.
- **DR-8 Say who brings what.** When a text names a role or a meeting, say what each person brings or does.

### Timeless text

- **DR-9 Only what exists.** Describe only what the product does now. Do not write "currently", "soon", "at the moment", "coming soon", "momenteel", "binnenkort", or "nu nieuw" outside a `whats-new` or `changelog` page. Mark a preview feature with a status label. Check: PC-TIME.

### Facts

- **DR-10 Live facts.** Fetch each fact about another product live (`WebFetch`), not from memory. Such a fact is about a host, an API, a plan, a price, or a version. Check: PC-FACT and the source verifier.
  - Mark the fact. In a doc set, write a row in `facts.md` with the URL and the fetch date, and put the marker of DR-11 after the sentence. Outside a doc set, link the source in the sentence.
  - In the report, give the URL and the fetch date of each fact that you fetched.
- **DR-11 Fact marker.** Put the marker after the sentence, on the same line: `<!-- fact:F12 -->` in a `.md` page, `{/* fact:F12 */}` in an `.mdx` page. The reader does not see the marker. The syntax is a one-way door, because the checkers find the facts by it.
- **DR-12 Plan conditions.** A feature that depends on a plan gets the condition in the text: "On GitHub Team and higher, ...".
- **DR-13 Open facts.** A fact that you cannot confirm gets a `TODO:` on the page, and the page gets `blocked_by` with the ID of an open decision. Check: PC-LEAK, PC-OPEN.

### Images

- **DR-14 Kind.** An image is informative or decorative. A decorative image has an empty alt text. Only the start page has a decorative picture.
- **DR-15 Alt text.** The alt text of an informative image has 155 characters or fewer. Check: PC-IMG.
- **DR-16 Legend.** Each sign that carries meaning gets a legend on the same image, or a new reader can name the sign without help. Check: PC-IMG and the blind symbol test.
- **DR-17 Text first.** An image does not hold information that the text does not give. An image has no code, no secrets, and no personal data. Crop a screenshot to the part of the step.
- **DR-18 Two rounds.** An image request gets 2 review rounds at most. Each round checks the meaning first, then the quality. Check: PC-IMG.

### Tables and lists

- **DR-19 Intro sentence.** Put a sentence before each table and each list that says what it gives.
- **DR-20 Parallel form.** The cells of one column follow one sentence pattern. The items of one list follow one pattern. Check: the parallel form reviewer.
- **DR-21 Simple cells.** One sentence in a cell. No merged cells. No list with one item.

### Example data

- **DR-22 Safe examples.** Use `example.com`, `example.org`, and made-up names in examples. Do not show a real key, token, host, or local path. Check: PC-LEAK.

### Rules with "always" or "never"

- **DR-23 State the cases.** A recommendation with "always", "never", "altijd", or "nooit" states its condition. It also gives the cases where another action fits, in a decision table when there are two or more. Check: the rule cases reviewer, with `pagecheck.py --list-absolutes`.

### Inclusive words

- **DR-24 People.** Write "you", the plural, or singular "they". Dutch: "persoon met een beperking", not "gehandicapte". Do not use words that exclude a group.

### Plain language

- **DR-25 ISO 24495-1.** Test each page against the four principles of ISO 24495-1. The reader gets what they need (relevant) and finds it (findable). The reader understands it (understandable) and can use it (usable).
- **DR-26 No level claims.** Do not write how many people understand a reading level. The common numbers have no good source.
- **DR-27 Readers test.** A doc set has a plan for a task test with real readers. An agent review finds gaps, but it does not replace real readers. Check: the task test proxy.
- **DR-28 Standard name.** Cite the standard as "ASD-STE100 Issue 9 (2025-01-15)". The skills apply its writing rules, not its licensed dictionary. Do not promise that a text is "STE-compliant".
- **DR-29 No contractions.** Write "do not", not "don't". This is the house choice, also where other style guides differ. `style.md` records it as `contractions: no`.

### Translation

- **DR-30 One source language.** Each page set has one source language. Write it in that language. The other language is a rewrite for its readers, with the same terms table and the same examples.
- **DR-31 Keep the identifiers.** A translation keeps each identifier, error code, and code sample. It uses each UI label as the product shows it in that language.
- **DR-32 Own language rules.** Each language follows its own rules: the Dutch title form (object and infinitive), the Dutch UI label, the Dutch number form.
- **DR-33 Source commit.** Each translated page has `source_commit`, so that a check finds a page that is behind its source.
- **DR-34 Fallback.** A missing page falls back to the source language with a notice. A language goes live only with the full set of the start page, the tutorial, and the top tasks.
- **DR-35 Human review.** A machine translation is a draft. A person who reads the language reviews it.

## End users

These rules apply when the audience is `end-user`.

- **DR-40 Words of the UI.** Use the words of the product UI, in English and in Dutch pages (`language.md` gives the Dutch rule). Explain each other term at its first use (DR-7).
- **DR-41 Short paragraphs.** Keep a paragraph at 5 sentences or fewer. The limit of `doccheck.py` (6) stays the error. Check: by hand, because no checker counts 5.
- **DR-42 Process first.** Explain the process before the roles of the process. Give each role a status: required, optional with what it adds, or not applicable. Check: PC-ROLES, PC-PLAN-ORDER.
- **DR-43 No local data.** An end-user page has no `localhost`, no file path of a developer, and no command line. Check: PC-LEAK.
- **DR-44 Page length.** A task page gives a warning above 600 words, and a second warning above 1,200 words. Split such a page by task or by variant. Check: PC-LEN.

## Developers

These rules apply when the audience is `developer`.

- **DR-51 Complete samples.** A code sample runs as it is. Show an omission as a comment in the code, for example `# ...other fields`.
- **DR-52 Intro and output.** A code sample has an intro sentence that ends with a colon: "This command starts the server:". After the sample, show the expected output. Check: PC-CODE.
- **DR-53 Tested samples.** The front matter field `samples_tested` names the CI job that runs the samples, or `no`. Check: PC-CODE.
- **DR-54 Auth first.** A quickstart gives the authentication before the first request, and the response after it. Check: PC-QS.
- **DR-55 Errors.** Each error code in the error catalogue has its cause, its fix, and whether a retry helps.
- **DR-56 Contract stays.** In a doc set, the OpenAPI file is a read-only input. Do not write, reformat, or save it again. List each missing description with its path and a proposed text in the report. A problem in the contract (the paths, the schemas, the status codes) is a finding for `dev-stack:api-design`.
