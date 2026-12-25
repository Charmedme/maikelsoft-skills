# Doc rules

These rules add to `language.md` for pages of a doc set: a user manual, developer docs, and the pages of the page skills. Each rule has an ID, so that a review can cite it. "Check" names the `pagecheck.py` rule or the reviewer of `gates.md` that tests the rule.

Each skill that has this file applies the section "Facts" to each page that it writes, also a single page without a call contract. Read the section "All docs", and then the section of the audience: "End users" for `end-user`, "Developers" for `developer`. For a page with `reader: child`, also read "Children". The default audience is `developer`. The decisions of a project (pronoun, UI verb, terms, domain rules) are in `docs/_meta/<set>/style.md`. A decision in `style.md` wins over a default in this file.

## Contents

- All docs
- End users
- Children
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
- **DR-7 Explain at first use.** On each page, the first use of a term with `explain` = yes links to the glossary. Or the same line explains the term: "**Three amigos**: a meeting of three roles". In a table, a glossary link for the term in one row of the table is enough. The term in alt text or in the text of a link to another page does not count as its first use. Check: PC-TERMS.
- **DR-8 Say who brings what.** When a text names a role or a meeting, say what each person brings or does.
- **DR-77 Define before use.** A page that defines a term gives the definition at the first use of the term, not after it. A term of the glossary links to its row at its first use on each page. The exception is a term with `explain` = no in the Terms table. Check: PC-TERM-ORDER, PC-TERM-FIRST, PC-TERMS.
- **DR-78 One term to use.** A glossary gives its terms in alphabetical order. A row that says "niet gebruiken" ("do not use") points to the term to use. Two rows never point to each other in this way, because then the reader has no term. Each entry is a heading, not a table row, so that a link can go to it. Check: PC-GLOSS-ORDER, PC-GLOSS-LOOP, PC-GLOSS-FORM.

### Timeless text

- **DR-9 Only what exists.** Describe only what the product does now. Do not write "currently", "soon", "at the moment", "coming soon", "momenteel", "binnenkort", or "nu nieuw" outside a `whats-new` or `changelog` page. Mark a preview feature with a status label. Check: PC-TIME.

### Facts

- **DR-10 Live facts.** Fetch each fact about another product live (`WebFetch`), not from memory. Such a fact is about a host, an API, a plan, a price, or a version. A sentence with the name of another product and a claim (a version, a number with a unit, a price, "ondersteunt") has a fact marker. Check: PC-FACT and the source verifier.
  - Mark the fact. In a doc set, write a row in `facts.md` with the URL and the fetch date, and put the marker of DR-11 after the sentence. Outside a doc set, link the source in the sentence.
  - In the report, give the URL and the fetch date of each fact that you fetched.
- **DR-11 Fact marker.** Put the marker after the sentence, on the same line: `<!-- fact:F12 -->` in a `.md` page, `{/* fact:F12 */}` in an `.mdx` page. The reader does not see the marker. The syntax is a one-way door, because the checkers find the facts by it.
- **DR-12 Plan conditions.** A feature that depends on a plan gets the condition in the text: "On GitHub Team and higher, ...".
- **DR-13 Open facts.** A fact that you cannot confirm gets a `TODO:` in an HTML comment on the page: `<!-- TODO: de prijs (OPEN-4) -->`, or `{/* TODO: ... */}` in an `.mdx` page. The page gets `blocked_by` with the ID of an open decision. The reader does not see the comment, and the site check refuses a visible TODO. Check: PC-LEAK, PC-OPEN.

### Images

- **DR-14 Kind.** An image is informative or decorative. A decorative image has an empty alt text. Only the start page has a decorative picture or an illustration.
- **DR-72 Signs in the alt text.** The signs of an illustration go into its alt text, for example "De robot is een agent, de zeshoek is een besluit van een mens". The visible caption is one short line. No line under an image says that an AI made it. Check: PC-CAPTION.
- **DR-15 Alt text.** The alt text of an informative image has 155 characters or fewer. It says what the image shows ("Kaart van de klus, met de knop Klus openen"). It does not start with "Ontwerp van" or "Screenshot of": the caption says that. Check: PC-IMG, PC-ALT.
- **DR-16 Legend.** Each sign that carries meaning gets a legend on the same image, or a new reader can name the sign without help. Check: PC-IMG and the blind symbol test.
- **DR-17 Text first.** An image does not hold information that the text does not give. An image has no code, no secrets, and no personal data. Crop a screenshot to the part of the step.
- **DR-18 Two rounds.** An image request gets 2 review rounds at most. Each round checks the meaning first, then the quality. Check: PC-IMG.

### Tables and lists

- **DR-19 Intro sentence.** Put a sentence before each table and each list that says what it gives.
- **DR-20 Parallel form.** The cells of one column follow one sentence pattern. The items of one list follow one pattern. Check: the parallel form reviewer.
- **DR-21 Simple cells.** One sentence in a cell. No merged cells. No list with one item.
- **DR-71 Overview before detail.** Explain each part before the table or the section that combines the parts. A reference page first gives each role with its goal, and then the matrix of roles for each work process. A table or a section uses no term that only a later section explains. Check: PC-ORDER. It is an error on a reference page and a warning on an explanation or a process page.
- **DR-73 Only what the reader needs.** A status note says what the reader must know now: "Een item met (gepland) bestaat nog niet." Reader text has no design date and no history of versions. That history goes on the page "Wat is nieuw". Check: PC-HISTORY.
- **DR-74 Friendly, specific titles.** A title names the topic in the words of the reader: "Voor wie is deze handleiding?", not "Wat is dit?" or "Overzicht". Check: PC-TITLE-VAGUE.
- **DR-68 Say it once.** A sentence of 5 words or more stands on 3 pages at most. Some sentences fit every page, for example "Dit geldt voor: Household in de browser". Such a sentence is filler: say it once, on the about page or the start page. Put the most important information first. Check: PC-REPEAT.
- **DR-75 Counts that match.** A number word in the text gives the number of items of its list, its table, or its image. "Het bord heeft vijf delen" needs five parts in the image too. A claim about all items ("elke kolom heeft een limiet") holds for each item. Check: PC-COUNT and the count and claim reviewer.
- **DR-76 Reader text only.** A page has no note of the writer for the team: "Wij vonden geen bron", "Dit is nog een open vraag in het ontwerp". Put such a note in the report, or in an `OPEN-n` row of `style.md`. Give the reader the fact that holds now. Check: PC-WRITER-NOTE.

### Versions

- **DR-79 Name the version.** A set with 2 or more versions in `live_versions` of `style.md` gives `applies_to` on each page. A new item has the label "Sinds versie 4.2" ("Since version 4.2") as plain text next to the item. Do not write "Nieuw" alone, because the label is wrong after the next release. Do not mark the version only with a colour. Check: PC-SINCE.

### Callouts

- **DR-80 Callout use.** A warning callout (`:::caution` or `:::danger`) is for a risk of data loss, or for a step that the reader cannot undo. A note or a tip gives a fact that helps but that the task does not need. Give one callout for each screen at most. A page with a callout in each part trains the reader to skip them. Check: the parallel form reviewer.

### Example data

- **DR-22 Safe examples.** Use `example.com`, `example.org`, and made-up names in examples. Do not show a real key, token, host, or local path. On an end-user page, write no address in the text: name the field in words ("je e-mailadres"), or put the example in code (`partner@example.com`). The site of a manual refuses an example domain in the text (A30). Check: PC-LEAK, PC-EXAMPLE.
- **DR-66 Contact data.** A public page shows an e-mail address or a phone number of a person only after the yes of the owner at G-contact (`gates.md`). The source repository can hold a real address of a person, and a public page makes it public for good. Without the yes, name the route in words ("via de knop Help in de app"). Check: PC-CONTACT.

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
- **DR-34 Complete language.** A language of `languages` has a reviewed translation of each source page before G-release. Only the owner can name a smaller scope, at G-plan. A translated page then links to no page without a translation. The fallback page of the site, with its notice, is for a reader who types an old address, not a plan.
- **DR-35 Human review.** A machine translation is a draft. A person who reads the language reviews it.

## End users

These rules apply when the audience is `end-user`.

- **DR-40 Words of the UI.** Use the words of the product UI, in English and in Dutch pages (`language.md` gives the Dutch rule). Explain each other term at its first use (DR-7).
- **DR-41 Short paragraphs.** Keep a paragraph at 5 sentences or fewer. The limit of `doccheck.py` (6) stays the error. Check: by hand, because no checker counts 5.
- **DR-42 Process first.** Explain the process before the roles of the process. Give each role of the process a status: required, or optional with what it adds. A role that the process does not use has no row. Check: PC-ROLES, PC-PLAN-ORDER.
- **DR-43 No local data.** An end-user page has no `localhost`, no file path of a developer, and no command line. Check: PC-LEAK.
- **DR-44 Page length.** A task page gives a warning above 600 words, and a second warning above 1,200 words. Split such a page by task or by variant. Check: PC-LEN.
- **DR-45 Screen image.** A how-to or a tutorial with 4 steps or more shows the screen of the task (`image-rules.md`). Use a screenshot, a crop, a screen from the design, or for a terminal task the commands in code. The first screen from the design on a page has the caption "Voorbeeld" ("Example"), so that the reader does not take it for the app. On a page for a child, it is "Zo ziet het er ongeveer uit", and the next design screens have none. Write the alt text for the reader of the page, and show each image once on a page (PC-SHOT, PC-IMG, PC-IMG-SAME).
- **DR-69 Short "still stuck" list.** The list under "Lukt het nog niet?" ("Still stuck?") has 4 items or fewer, the most likely cause first. A troubleshooting page has a symptom title and one heading for each cause. Give 5 problems or more of one topic pages of their own, because a long list of causes makes the reader search. Check: PC-STILL.
- **DR-67 One caption and one language.** A page for a child gives the caption of a design image once, under its first screen. The same caption under each step is noise. The text in an image is in the language of the page. Check: PC-IMG, with the column `lang` of `images.md`.
- **DR-46 Start image.** The start page has one hero image or illustration. Check: PC-SHOT.
- **DR-47 No code names.** Use the words of the screen, not a name from the code: "Wacht op goedkeuring", not "PendingApproval". Check: PC-CODE-NAME.
- **DR-48 Dutch labels.** A Dutch page uses the Dutch label of `labels.md`. When the product has no Dutch label yet, use the Dutch proposal of step 3. A heading never is an English label. An English label is the last choice, on an adult page only, with one explanation on the page. A label without a source or with an `OPEN-n` status blocks the release of each page that uses it. Check: PC-LABELS.
- **DR-49 Only real values.** Show a fact, a field, or a table row only when it has a real value. Do not write "niet van toepassing", "n.v.t.", or "nog niet bekend" in a page for readers: leave out the row or the field. A matrix of roles and processes gives "–" for a role that a process does not use. A line under the table explains "–" (owner lesson 3: required, optional, or not used). Check: PC-NA, PC-FM, PC-LEAK.
- **DR-50 No dead end.** The fix of a problem page gives the steps, or links to the page with the steps. "Neem een abonnement" alone is not a fix: say where and how. Check: PC-DEADEND.
- **DR-57 Value lists.** A page that lists the values of one thing gives one table, for example the statuses of a chore. Each row has the Dutch name in bold, what it means, and what the reader does. Use 2 sentences at most for each value. Do not give each value its own heading with a paragraph, because readers scan a value list. Check: PC-VALUES.

## Children

These rules apply to a page with `reader: child`, for a child of about 8 to 12 years. The level is A2: lower than the B1 of `language.md`. "Pages for a child" in `page-types.md` gives the form of the page.

- **DR-60 Short steps.** 5 steps at most, one action in each step, and a screen image for each step: the crop of the part that the step names. A page shows each image once (DR-45). Check: PC-CHILD, PC-IMG.
- **DR-70 One sentence for each step.** A step for a child is one sentence of 12 words or fewer, with the action first: "Kies **Klaar melden**". Put a condition, a hint, or a second action into its own step, or onto one line after the steps. Examples: "Moet er een foto bij?" and "Dat is de knop met drie streepjes". The reason: children skip long instructions (NN/g), and a group 8 reader reads 12 words in a sentence (Netwerk Mediawijsheid). Check: PC-CHILD-STEP (error).
- **DR-61 Short words.** 12 words or fewer in a sentence. Use short, common words. A word of more than 15 letters is a warning. Check: PC-CHILD.
- **DR-62 Concrete words.** Name what the child sees and does: "de knop", "je lijst", "je munten". Do not use an abstract term ("beoordeling", "saldo", "deeltaak"), unless the screen shows it. Then explain it in the same sentence. Check: the jargon test with the audience "kind van 8 tot 12 jaar".
- **DR-63 Own path.** A page for a child links only to pages for children, the start page, and the glossary. Check: PC-READER.
- **DR-64 Help line.** When a child cannot fix a problem alone, the page says who helps. It gives the sentence that the child can say: `Lukt het niet? Vraag je ouder: "Wil je mijn klusje nakijken?"` Give the help line once, at the end of each page for a child. The sentence fits the task of the page: "Wil je me helpen met de foto?" So it is not the same on 3 pages or more. Check: PC-CHILD, PC-CHILD-END, PC-HELP-SAME.
- **DR-65 No English for a child.** A page for a child uses only the Dutch labels of `labels.md` (or the proposals), with no explanation in brackets. A label that has no Dutch label and no proposal stops the page. Check: PC-LABELS, and the jargon test for a child, which must pass before G-release.

## Developers

These rules apply when the audience is `developer`.

- **DR-51 Complete samples.** A code sample runs as it is. Show an omission as a comment in the code, for example `# ...other fields`.
- **DR-52 Intro and output.** A code sample has an intro sentence that ends with a colon: "This command starts the server:". After the sample, show the expected output. Check: PC-CODE.
- **DR-53 Tested samples.** The front matter field `samples_tested` names the CI job that runs the samples, or `no`. Check: PC-CODE.
- **DR-54 Auth first.** A quickstart gives the authentication before the first request, and the response after it. Check: PC-QS.
- **DR-55 Errors.** Each error code in the error catalogue has its cause, its fix, and whether a retry helps.
- **DR-56 Contract stays.** In a doc set, the OpenAPI file is a read-only input. Do not write, reformat, or save it again. List each missing description with its path and a proposed text in the report. A problem in the contract (the paths, the schemas, the status codes) is a finding for `dev-stack:api-design`.
