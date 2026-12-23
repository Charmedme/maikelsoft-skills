# Research of optimization run 3: visual quality, blocking states, headings, and translation

This file is the research of run 3 of 3 of the loop on `doc-manual`, `doc-site`, and `doc-workflow` (dev-docs). The date is 2026-12-23. The input was the open defects of run 2.

The visual score of the help site was 2.44 and 2.56 of 3. The bar is 2.7. This run looks only for new advice that a script can check. Run 1 and run 2 are in `research-run1.md` and `research-run2.md`.

Each source is in `sources/run3-<slug>.txt`, with its URL, the fetch date, and the excerpt. Failed fetches are in `sources/run3-failed.txt`.

The agent calculated the contrast values and OKLCH values in the colour findings from the published hex values (WCAG 2.x relative luminance). They are not quotes. A line that starts with "Proposal" is a rule that the agent derived from a source. No source states it as a rule.

## The most important findings

1. R3-06: dark neutrals have chroma of 0.02 or less and a cool hue (240 to 290). Radix, Primer, and Tailwind all do this.
2. R3-10: real help sites have a page for each blocking state, in the words of the reader. The test task "your trial ended" needs such a page.
3. R3-01 to R3-04: real systems use body text of 16 to 19 px. The line height is 1.5 to 1.75. A line has 65 to 75 characters. The spacing scale has a 4 or 5 px base.
4. R3-17: a problem page is a list of "If ..." blocks. Each block holds one cause and its fix. Apple, GitHub, and Microsoft do not use the headings "Oorzaak / Oplossing / Controleren".
5. R3-14: each task page that changes something says how to undo it, or says that it cannot be undone.

## P1: visual quality of the site

### R3-01 Body size and line height

- Sources: `govuk-typography2`, `govuk-text-width`, `tailwind-typography-styles`, `radix-themes-typography`, `wcag-reflow-spacing`.
- GOV.UK body text is 19 px with a 25 px line on a large screen (1.32).
- GOV.UK small body text is 16 px with a 20 px line.
- Tailwind prose is 16 px with a line height of 1.75.
- Radix Themes has a default line height of 1.5.
- WCAG 1.4.12 says that nothing breaks at a line height of 1.5.
- Check: body 16 to 19 px, line height 1.5 to 1.75, headings 1.1 to 1.35.
- Changes: `sitetokens.py` (body size and line height tokens). New site check: the computed body line height is 1.5 or more.

### R3-02 Measure of the text column

- Sources: `baymard-line-length`, `butterick-line-length`, `butterick-line-spacing`, `wcag-visual-presentation`, `govuk-layout`, `primer-typography`, `tailwind-typography-styles`.
- Baymard: 50 to 75 characters. Butterick: 45 to 90 characters.
- GOV.UK: 75 characters or fewer. Primer: about 80 or fewer. WCAG 1.4.8 (AAA): 80 or fewer.
- Tailwind prose uses `max-width: 65ch`.
- Butterick gives a line spacing of 120% to 145% of the point size.
- Check: `max-width` of the text column is 60ch to 75ch.
- Changes: `site-rules.md`, rule "Text column". New site check: the longest paragraph in the 1440 px screenshot has 45 to 80 characters in a line.

### R3-03 Type scale

- Sources: `tailwind-typography-styles`, `radix-themes-typography`, `type-scale-ratios`, `utopia-type`.
- Tailwind headings: h1 2.25em, h2 1.5em, h3 1.25em.
- The Radix Themes scale is 12, 14, 16, 18, 20, 24, 28, 35, and 60 px.
- Common ratios are 1.125, 1.2, 1.25, and 1.333.
- Utopia starts at 18 px on 360 px with ratio 1.2. It ends at 20 px on 1240 px with ratio 1.25.
- Check: the page has 7 or fewer different font sizes.
- Check: two neighbour sizes have a ratio of 1.125 to 1.333.
- Check: the line height of a heading is less than the line height of the body.
- Changes: `sitetokens.py`, a type scale of 6 or 7 steps with one ratio. New site check: count the distinct computed font sizes of the home page and of one task page.

### R3-04 Spacing scale

- Sources: `govuk-spacing`, `govuk-typography2`, `primer-size`.
- GOV.UK spacing is 5, 10, 15, 20, 25, 30, 40, 50, and 60 px.
- Each GOV.UK line height is a multiple of 5 px.
- Primer uses a base of 4 px. It has steps such as 2, 6, and 12 px.
- Primer stack gaps are 8, 16, and 24 px. Control heights are 24, 28, 32, 40, and 48 px.
- Primer breakpoints are 320, 544, 768, 1012, and 1280 px.
- Check: each margin and padding in the CSS of `dist/` is a multiple of 4 px, or a token.
- Changes: `sitetokens.py`, a spacing scale with a 4 px base. Site check: a margin or padding that is not on the scale gives a warning.

### R3-05 Body size for readers with a low reading level

- Sources: `utopia-type`, `apca-readability`.
- Utopia uses 18 px to 20 px for body text.
- APCA: body text of 18 px with weight 400 needs Lc 75. Lc 90 is the level for fluent reading at 14 px or more.
- Check: body text is 17 to 19 px in a manual with a child reader.
- Changes: `site-rules.md`, body size for a child manual.

## P2: colour

### R3-06 Dark neutrals are cool, with very low chroma

- Sources: `radix-slate-gray-hex`, `primer-neutral-hex`, `tailwind-neutral-oklch`, `evilmartians-oklch`, `linear-ui-refresh`.
- Radix slate dark step 1 is #111113 (OKLCH L0.179 C0.004 H286).
- Primer dark step 1 is #0D1117 (L0.176 C0.014 H258).
- Tailwind zinc-950 is oklch(14.1% 0.005 285.8). Tailwind neutral has chroma 0 in each step.
- Each neutral step of these systems has chroma of 0.02 or less and a hue of 244 to 286.
- In OKLCH, hue 20 gives red and hue 90 gives yellow. A hue of 40 to 110 at low lightness gives brown.
- Linear moved to LCH. It says it wants "a more neutral and timeless appearance", with less blue chrome.
- Check: each neutral has C of 0.02 or less. When C is above 0.005, H is from 240 to 290.
- Changes: `sitetokens.py`, a hard limit on neutral chroma and hue in the light and the dark theme. Add the line "warmest neutral hue" to the report.

### R3-07 Surface steps and borders

- Sources: `radix-slate-gray-hex`, `primer-neutral-hex`, `linear-ui-refresh`.
- Radix slate dark: step 2 is 1.07:1 and step 3 is 1.19:1 on step 1.
- The OKLCH lightness of these steps is 0.179, 0.213, and 0.252. The steps are +0.034 and +0.039.
- Radix dark border step 6 is 1.65:1 and step 7 is 2.04:1. Primer dark border step 6 is 1.57:1 and step 7 is 1.92:1.
- Light: Radix border step 6 is 1.37:1 and step 7 is 1.53:1. Primer border step 6 is 1.43:1.
- Linear uses lightness for the elevation of "background, foreground, panels, dialogs, and modals".
- Check: an elevated surface has L +0.03 to +0.04 over the surface below it.
- Changes: `sitetokens.py`, dark surface steps with a fixed L step. These values confirm the borders of run 2 (1.55:1 light, 1.80:1 dark).

### R3-08 Contrast targets

- Sources: `wcag-contrast-min`, `apca-readability`, `radix-slate-gray-hex`, `primer-neutral-hex`.
- WCAG 1.4.3 needs 4.5:1, and 3:1 for large text (18 pt is 24 px, and bold 14 pt is 18.5 px).
- The text steps of real systems are well above this.
- Radix step 11 is 5.79:1 in light and 9.06:1 in dark. Step 12 is 15.98:1 and 16.25:1.
- Primer text step 9 is 6.11:1 in light and 6.50:1 in dark.
- A solid step 9 is only 3.2 to 3.7:1. Use it for fills and borders, not for text.
- APCA as a second check: prefer Lc 90 for body text at 14 px or more. Lc 75 is the minimum for body text at 18 px.
- APCA: Lc 60 is for other content text. Lc 45 is for large headlines.
- Proposal: body text at 7:1 or more in both themes, and muted text at 4.5:1 or more.
- Changes: `sitetokens.py`, the pairs "body on bg" (7:1) and "muted on bg" (4.5:1), and an APCA value in the report. Site check B19 reads the computed colour.

### R3-09 One grey and one accent

- Sources: `radix-custom-palettes`, `radix-understanding-scale`.
- Radix says that a neutral `gray` "will work well with any hue".
- Or pair a grey with the hue of the accent. Slate goes with blue, indigo, sky, and cyan.
- Radix warns: "be careful when using saturated grays for your app background, especially in dark mode".
- Step 9 has "the highest chroma of all steps in the scale".
- Check: the page background has chroma of 0.005 or less. The accent is the only token with chroma above 0.05.
- Changes: `sitetokens.py`. The grey is slate (cool) when the accent is blue. Else it is neutral.

### R3-16 The role of each neutral step

- Sources: `radix-understanding-scale`, `primer-color-usage`.
- Radix: 1 app background, 2 subtle background (cards, sidebars, code), 3 element background, 4 hover, 5 active.
- Radix: 6 subtle border, 7 border and focus ring, 8 hover border, 9 solid, 10 hover solid, 11 low-contrast text, 12 high-contrast text.
- Primer: steps 1 to 6 are backgrounds. Steps 7 and 8 are borders. Steps 9 and 10 are text and icons.
- Primer says that step 9 is the minimum for text.
- Check: each token has one role from this list. No text colour is a border or a surface token.
- Changes: `sitetokens.py`, name each neutral by its role. Site check B19.

## P3 and P4: blocking states, placeholders, undo, and help

### R3-10 A page for each blocking state

- Sources: `ms365-expires`, `windows365-ends`, `google-workspace-trial`, `spotify-cancel-premium`, `apple-support-home`.
- The title is in the words of the reader. Examples: "What happens when your Microsoft 365 subscription expires" and "About your Google Workspace free trial".
- The Microsoft page has the H2 "If your Microsoft 365 subscription has expired".
- It tells what stays (the files) and what stops (the apps run in reduced functionality). It also gives time limits: 3 months until frozen and 6 months until deleted.
- Windows 365 names the stages: Expired, Disabled, Deleted.
- Google suspends the account when the trial ends without billing. Billing reactivates it.
- The Apple Support home page has the cards "Change a subscription" and "Billing and payments".
- Check: the manual has a page for each state in the product facts. The states are trial ended, subscription ended, account not active, plan without the feature, and no permission.
- Check: each page has the words of the reader in its title (abonnement, proefperiode, verlopen).
- Changes: `manual-pages.md`, new page kind "Blocking state". New check PC-STATE-PAGE: each state has a page, or a line "TODO: not decided" in the plan. `doc-workflow`: the state list is a gate before the page list.

### R3-11 Order of a blocking-state page

- Sources: `ms365-expires`, `netflix-restart`, `atlassian-jsm-downgrade`, `windows365-ends`.
- The order has 5 parts. 1 What you can still do. 2 What stops. 3 How long (days or months). 4 How to continue. 5 What happens to your data.
- Netflix says what it keeps: "Profiles, My List, game saves, and payment information". It also says that the billing date can change.
- Atlassian says "Assets data remains intact". It also says that data stays for 60 days after a cancel.
- Check: the page gives the time limit as a number, or says that the limit is not decided.
- Changes: `manual-pages.md`, the five parts of the page. New check PC-STATE-PARTS: a warning when the page has no number and no "TODO".

### R3-12 Who can use this

- Sources: `github-docs-permissions-note`, `atlassian-jsm-downgrade`.
- Put one statement at the top of a page for a feature that needs a plan or a role. It gives the role and the product.
- GitHub says that these statements "tell readers who can use the feature". They "do not need to explain why".
- Atlassian opens with: "Assets is available only on JSM Premium or Enterprise." The next sentence says that access ends on a downgrade.
- Check: a page of a plan feature or a role feature has this statement in its first 2 sentences.
- Changes: `manual-pages.md`, the line "Who can use this". New check PC-WHO-LINE.

### R3-13 A placeholder route when nothing is decided

- Sources: `govuk-service-unavailable`, `govuk-there-is-a-problem`, `wtd-docs-principles`, `github-troubleshooting-model`.
- GOV.UK says to "keep a general version ready". Update it as soon as you know more.
- Tell the reader what happened to the answers. Do not use vague words such as "maintenance" and "improvements". Do not use red text.
- GOV.UK: "Before a service opens, do not include contact information".
- GitHub known issues "help people confirm that the issue exists". Some have no workaround.
- Write the Docs says to cover a concept "in full, or not at all".
- Proposal: a placeholder page has 3 lines: what is not decided, what the reader can do now, and where the answer will appear. It has no invented contact and no invented date.
- Changes: `doc-contract.md`, the form of a placeholder page. New check PC-TODO-ROUTE: a "TODO" on a page of the reader needs these 3 lines.

### R3-14 Undo line on a task page

- Sources: `nng-heuristics-10`, `netflix-restart`, `spotify-cancel-premium`, `govuk-confirmation`.
- NN/g heuristic 3 says "Support Undo and Redo". It also says "Show a clear way to exit the current interaction".
- Netflix gives two routes. First a banner "Undo Cancel Request". Then the button "Restart Membership" on the account page.
- Spotify tells the reader that nobody can reactivate a free trial of zero price. This honest dead end is on the page.
- GOV.UK confirmation pages must say "what happens next and when".
- Check: each task page with a verb that changes or deletes (stop, annuleer, verwijder, betaal) has a line "Ongedaan maken" with the route. Or it says that the action cannot be undone, and what the reader can do.
- Changes: `manual-pages.md`, the "Undo line". New check PC-UNDO.

### R3-15 The help block at the end of a page

- Sources: `apple-wont-update`, `github-docs-footer`, `atlassian-support-footer`, `ms365-expires`, `govuk-service-unavailable`.
- Apple: `Need more help? Tell us more about what's happening, and we'll suggest what you can do next`.
- GitHub: "Was this helpful", "Still need help?", "Ask the GitHub community", "Contact support".
- Microsoft: "Need more help?". Atlassian: "Not finding the help you need?".
- GOV.UK: contact information is only for a need of the user, and not before the service opens.
- Proposal: when no channel exists, the block has a feedback line (a page vote, or a named person such as the parent). It never has an empty "Contact" heading.
- Changes: `doc-contract.md`, the help block has 1 to 3 items, and each item has a working target. Site check: the footer labels come from a fixed list.

## P5: headings of problem pages and process pages

### R3-17 If-blocks for a problem page

- Sources: `apple-wont-update`, `github-docs-troubleshoot-real`, `ms-troubleshooting-template`, `github-troubleshooting-model`, `atlassian-jsm-downgrade`.
- Apple opens with what the update needs, and lists the reasons. Then it has one H2 for each reason.
- Apple examples: `If your device doesn't support new software`, `If there's not enough space to update`, `If the download takes a long time`.
- The order goes from simple to involved. The last block is `If you still can't install ...`.
- GitHub: the title is the error ("Error: Permission denied (publickey)"). Each H2 is a check, as an imperative: "Check that you are connecting to the correct server".
- GitHub title patterns: "Troubleshooting FEATURE", "Error: ERROR NAME", "Known issues for PRODUCT".
- Microsoft template: "Potential quick workarounds", then "Cause 1: <key info of the cause>" with "Solution 1: <key info>" under it.
- Atlassian: the page has only Summary and Solution.
- Dutch forms: "Als de knop grijs is", "Als je het scherm niet ziet", "Controleer of je bent ingelogd".
- Check: no heading of a problem page is only "Oorzaak", "Oplossing", or "Controleren".
- Check: a page has 4 or fewer cause blocks. One block holds the cause and its fix.
- Changes: `manual-pages.md`, the heading form of a problem page. PC-PARTS accepts "Als ..." blocks. New check PC-HEAD-GENERIC: a heading of one word from the list gives a warning.

### R3-18 Heading rules

- Sources: `google-headings`, `ms-style-headings`, `ms-troubleshoot-style`.
- A task heading starts with a bare verb ("Create an instance"). A concept heading is a noun phrase.
- Do not repeat the page title in a heading. Do not put a link in a heading.
- Microsoft: "Avoid having two headings in a row without text in between".
- Microsoft: when you cannot find two distinct topics, skip the second-level headings.
- Use a parallel form ("Create a profile", "Add an account"). An intro sentence must not repeat the heading.
- Check: no 2 headings in a row. No single H2 under an H1. Sister headings have the same form. No link in a heading.
- Changes: heading checks in `manual-pages.md` and in `doccheck`. PC-HEAD-PARALLEL (warning).

### R3-19 Title and description length

- Sources: `govuk-style-guide`, `ms-learn-metadata`, `intercom-better-help`, `govuk-error-message`.
- GOV.UK: a title has 65 characters or fewer, in sentence case, with no full stop.
- Microsoft Learn: a description has 75 to 300 characters. The template comment gives 115 to 145.
- Intercom: a description has 140 characters or fewer. The title is action-based.
- GOV.UK: a message says what happened and how to fix it. It uses the words of the question.
- Check: title 65 or fewer. Description 115 to 145, with a warning outside 75 to 160.
- Changes: `manual-pages.md`, front matter. PC-TITLE-LEN and PC-DESC-LEN.

### R3-20 A task page does not teach

- Source: `diataxis-howto`.
- A how-to title says exactly what the guide shows. The form is "If you want x, do y".
- Do not teach on the page. Link to the background. The source says "practical usability is more helpful than completeness".
- Changes: `manual-pages.md`. A task page has no explanation of more than 2 sentences before the steps.

## P6: plain language for children, parents, and translation

### R3-21 Adult pages in Dutch

- Sources: `taalcentrum-vu-5-tips`, `zoekeenvoudigewoorden`, `rijksoverheid-b1-taaltips`.
- At most about 15 words in a sentence. A sentence of 10 words reads better.
- Use linking words (omdat, daarom, eerst, daarna, vervolgens), active verbs, and sub-headings.
- Test the words on zoekeenvoudigewoorden.nl. It has word lists for B1 and A2.
- Rijksoverheid.nl writes at B1, at A2 where possible, and at B2 only in exceptional cases. It measures the level once a year.
- Check: the average sentence length of a page is 15 or fewer. The `doccheck` maximum of 20 stays.
- Changes: `doc-manual`, adult pages at 15 words on average. Add an optional word-list check against the B1 list.

### R3-22 Child pages in Dutch

- Sources: `teksttype-kinderen`, `zwijsen-avi`.
- Use short sentences and short words. Do not use an idiom unless you explain it. Do not patronise. Read the text aloud.
- The AVI levels depend on word length, syllables, and sentence form. Zwijsen gives no numbers.
- At E3 the words have 1 or 2 syllables. At M4 and E4 they have up to 3. From M5 the length of a word has no limit.
- Proposal: for a child of 8 to 12, explain or replace a word of 4 syllables or more. The average is 2 syllables or fewer.
- Changes: `doc-manual`, new check PC-CHILD-LONGWORD (warning). PC-CHILD-STEP stays at 12 words.

### R3-23 English for translation

- Sources: `howlane-fed-plain-short`, `maryland-plain-language`, `google-accessible-text`, `ms-contrib-text-voice`.
- The OPM guidance gives 15 to 20 words a sentence on average. Google says fewer than 26 words in each sentence.
- A paragraph has "no more than 150 words in three to eight sentences".
- Define a term in the same paragraph. Use "use", not "utilize". Use "because", not "since", when it gives a cause.
- Use "preceding" and "following", not "above" and "below".
- Check: a banned word list (`utilize`, `in order to`, `in addition`, `above`, `below`) and a paragraph of 150 words or fewer.
- Changes: `language.md` stays the source. `set-workflow.md`, "More than one language": the banned word list for the source text.

## P7: UI strings and translated pages

### R3-24 The 404 page of each locale

- Sources: `starlight-i18n-404`, `starlight-404-issue`, `govuk-page-not-found`.
- The Starlight key `404.text` says "Page not found. Check the URL or try using the search bar." It works only for the default locale.
- A translated 404 needs a file `src/content/docs/<locale>/404.md`. The host must serve it for unknown paths of that locale.
- The maintainer says "Starlight has no control over 404 behaviour". It does not work in `astro dev`. Preview it at `/<locale>/404`.
- GOV.UK 404 text: no jargon ("404", "bad request"), no "oops", no blame. It says "If you typed the web address, check it is correct".
- Check: `dist/<locale>/404.html` exists for each locale. It has the `lang` of that locale and no sentence of another locale.
- Changes: `scaffold_langs.py`, write a `404.md` for each locale. Site check A36-b: a 404 page for each locale. The host rule goes in `set-workflow.md`.

### R3-25 UI string files

- Sources: `starlight-i18n-404`, `docusaurus-i18n-tutorial`.
- Starlight UI strings are in `src/content/i18n/<locale>.json`. Translate the values and keep the keys. One example is `sidebarNav.accessibleLabel` ("Main").
- Docusaurus: `write-translations --locale fr` extracts `code.json` and the files for the navbar and the footer.
- In Docusaurus the sidebar category labels need their own entries. The command reads only static strings.
- Check: each key of the default file is in the locale file. No value is equal to the English value.
- Changes: site check A36-c: the key list of the locale file is complete, and no value is equal to the source language.

### R3-26 A check for source-language text on a translated page

- Sources: `franc-language-detect`, `axe-valid-lang`.
- The library franc detects the language of a text. The default minimum is 10 characters. The author warns that it gives poor results on short samples.
- It returns ISO 639-3 codes (`nld`, `eng`, `deu`).
- axe has the rules `html-has-lang` and `valid-lang`.
- Proposal: split each page into text blocks of 40 characters or more. Detect the language of each block. Warn when it is not the `lang` of the page. Skip a block that has its own `lang` attribute.
- In Python, a count of the most common words of each language does the same.
- Changes: `pagecheck_i18n.py`, PC-TRANS-FOREIGN (warning). Site check A23 stays.

## P8: quality checklists for manuals

### R3-27 IEC/IEEE 82079-1

- Source: `tcworld-82079`.
- The standard has 7 quality principles: completeness, minimalism, correctness, conciseness, consistency, comprehensibility, and accessibility.
- The evaluation includes "an empirical effectiveness check involving persons previously unfamiliar" with the product.
- Comprehensibility needs "plain text and terminology, clear illustrations, safety signs".
- The summary page does not list the numbered requirements.
- Changes: `doc-workflow`, the final gate lists these 7 words as the review questions. The user test uses a person who has not seen the manual.

### R3-28 Write the Docs and NN/g

- Sources: `wtd-docs-principles`, `nng-heuristics-10`, `nng-writing-for-web`.
- Write the Docs: skimmable, current, discoverable, addressable, cumulative, and complete.
- Write the Docs: "Consider incorrect documentation to be worse than missing documentation".
- NN/g heuristic 10: help is "easy to search and focused on the user's task". It is concise, has "concrete steps", and appears in context.
- NN/g reading study: 79% of users always scanned a new page.
- Concise text gave +58%. A scannable layout gave +47%. Objective language gave +27%.
- Use "meaningful sub-headings", not "clever" ones. Put one idea in a paragraph.
- Changes: `doc-workflow`, gate "found by the words of the reader". The text reviewer checks that sub-headings have meaning.

### R3-29 Help article practice

- Source: `intercom-better-help`.
- Choose the type of the article first: how-to, best practice, FAQ, or troubleshooting.
- Use realistic data in screens. Never use real customer data. Do not crop in the middle of a button or word.
- Check: a screen shows no real name and no real e-mail address.
- Changes: `manual-pages.md`, "The screen of a step". PC-SHOT-DATA is a manual check.

### R3-30 Start pages of real help sites

- Sources: `apple-support-home`, `github-docs-home`, `stripe-docs-home`, `linear-docs-home`, `atlassian-support-footer`.
- Apple has the hero "Need help? Start here." and 10 task cards. Seven cards are products. Three are tasks: "Reset Apple Account password", "Change a subscription", "Billing and payments".
- GitHub has no hero. It has an H1, a search link, and 36 cards.
- Stripe has "Start here" with 9 tasks in 3 rows of 3. Then it has "Browse by product".
- Linear has an H1 and 11 H2 groups with about 103 links, and no cards.
- Atlassian has 8 cards. Each card has an icon, a title, and one line. The H2 below them is "Not finding the help you need?".
- Check: the hero has one H1, one sentence, and a search. A card has a title and one line. A task card starts with a verb, or with the thing of the reader. A manual has 10 cards or fewer.
- Changes: `site-rules.md`, hero and cards. Site check: 3 to 10 cards, and each card has one description of one sentence. `doc-manual`: at least one card for the billing or subscription state.

## Not found or not used

- The Apple Style Guide, the Mailchimp style guide (two pages), the Material 3 page, and the Apple HIG pages gave no usable text. The reasons are in `sources/run3-failed.txt`.
- The Material 2 dark theme page gave only a few notes. It also contained text for an AI model. The agent dropped the source.
- The agent could not read the Dutch PDFs of Stichting Lezen en Schrijven and the Taalpanel. The agent used Taalcentrum VU and Rijksoverheid instead.
- No Dutch source gives a number for the words in a text for children. The number of syllables in R3-22 is a proposal.
- No source gives a length for a help article. Intercom gives only 140 characters for the description.
- The Netflix and Spotify pages give no time limit for a cancelled account. The agent reports this gap and does not fill it.
