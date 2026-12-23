# Research of optimization run 2: manuals, help sites, and palettes

Run 2 of 3 of the loop on `doc-manual`, `doc-site`, and `doc-workflow` (dev-docs 2.4.0), 2026-12-22. The input was the 3 reviews of run 1 and the owner feedback. The owner liked the layout of demo 3b and the texts of demo 3, and not the brownish grey. Each source is in `sources/run2-<slug>.txt`, with its URL, the fetch date, and the excerpt. This file gives each finding, its advice, and the rule that it changes. Run 1 is in `research-run1.md`.

## Findings and rule changes

| No | Point of run 1 | Source | Advice | Change |
|---|---|---|---|---|
| 1 | The draft bar took a third of a phone screen | `govuk-phase-banner`, `primer-banner` | One row: a tag ("Alpha", "Beta") and one sentence, under a 1 px line, no colour block | `doc-site`: the phase line in `PageTitle.astro` and `sections.css`. Site check B14 warns above 48 px |
| 2 | A section of one page was a closed group | `starlight-sidebar`, `nng-accordions`, `govuk-navigate-a-service` | A page is a link, a group has 2 pages or more. "Hiding content behind navigation diminishes people's awareness of it" | `doc-site`: `MIN_GROUP` is 2 in `scaffold_plan.py`. A29 accepts a direct link for a section of one page |
| 3 | The start page was 4351 px high at 390 px | `nng-homepage-guidelines`, `govuk-mainstream-browse` | Few main starting points. GOV.UK changed a grid to a list, so that users "need less time to find the content" | `doc-manual`: 3 to 6 main topics, no topic that repeats an audience card (PC-START-TOPIC). `doc-site`: two columns from 800 px, no second list "Alle onderwerpen", B14 warns above 3200 px. The owner rule of run 1 stays: one heading for each topic, with a summary and a link |
| 4 | The light theme was flat | `starlight-props-css`, `primer-themes-css`, `m3-color-roles`, `geist-colors` | Real systems use a border of 1.4 to 1.9:1 (Primer #D1D9E0 1.43:1, Starlight gray-5 1.76:1). The surface step is small (1.06 to 1.09:1). Material 3 has surface tones 100, 98, 96, 94, 92 | `doc-site`: `surface` L 0.963 (1.09:1 on `bg`), `border` L 0.850 (1.55:1, dark 1.80:1), hero tint L 0.948. Two new pairs in the report of `sitetokens.py` |
| 5 | A screen did not show the button of its step. A child saw "Schermbeeld volgt" | `github-docs-screenshots`, `gitlab-images`, `google-images` | Use a screen only when it helps to find a small or hidden part. "Capture only the relevant UI". Alt text of 155 characters or fewer | `doc-manual`: PC-SHOT-LABEL and the rule "The screen of a step" in `manual-pages.md`. `doc-site`: no placeholder on a page for a child |
| 6 | A parent saw four causes and no step | `ms-troubleshoot-article`, `apple-restart-iphone` | The symptom, then the resolution. The cheapest fix first. The last heading is the route for more help | `doc-manual`: "The fix that helps most, first" in `manual-pages.md`. The headings of PC-PARTS stay, because they are a one-way door |
| 7 | No help route while G-contact is open | `govuk-contact-pattern` | The same help line at the same place, and say what happens next | `doc-contract.md`: a help line to a place that the reader can reach now, never an empty "Contact" heading |
| 8 | Glossary links went to the top of the list | `wcag-unusual-words`, `accessibility-nl-b1-kinderen` | Explain a word in the sentence (G112), or link to its definition (G55) | `doc-manual`: PC-TERM-LINK, and the rules "Words for a child" and "The glossary" |
| 9 | Two actions in one step | `google-procedures`, `ms-procedures` | One action in each step. Microsoft allows two short actions on the same screen for an adult. Sub-steps a, b, c | `doc-manual`: PC-CHILD-STEP stops "en kies" for a child. Adults keep the Microsoft rule. "Choices inside a step" as a list (demo 3) |
| 10 | "Moet je ouder je klus niet nakijken?" | `ligo-klare-taal`, `frankwatching-kinderen`, `accessibility-nl-b1-kinderen` | 10 words a sentence for a child, one message, no idioms, no double negatives. "Als het je niet lukt, kan je..." becomes "Lukt het je niet? ..." | `doc-manual`: PC-CHILD-NEG fires only on a negated must or two negations. A symptom question such as "Komt je beloning niet?" passes |
| 11 | 3 or 4 search results for each page | `pagefind-ranking`, `pagefind-weight-and-ignore`, `starlight-site-search` | The title weighs most, `h2` weighs 6. Sub-results come from the headings | `doc-site`: `pagefind-ui.mjs` shows no sub-results on a manual site |
| 12 | Take the reader along | `lve-begrijpelijke-taal`, `iplo-b1-schrijftips` | The core message first. Headings that tell the story. Linking words ("dus", "maar") | No new rule: `manual-pages.md` has it since run 1. The text reviewer checks it |

## Added during the run: no curved bars

The owner does not want "half bananas": a thick border on one side of a rounded box bends at the corners. GitHub Primer marks a flash or a callout with a full 1 px border, a tint, and an icon. GOV.UK inset text uses a straight bar with no radius. The skill now takes the Primer form for callouts and cards. Site check A35 reads the CSS of `dist/`, and B19 reads the computed style in light and dark.

## Added during the run: more languages

| Point | Source | Advice | Change |
|---|---|---|---|
| Locales and the picker | `i18n-starlight-i18n-guide`, `i18n-starlight-locale-reference`, `i18n-w3c-language-switch-select` | A root locale for the source. The label of each language in that language. No picker on a site of one language | `scaffold_langs.py`: `--lang nl,en,de`, labels such as "Deutsch" |
| Fallback | `i18n-starlight-i18n-ui-strings`, `i18n-github-docs-languages-readme` | A missing page shows the source with the notice `i18n.untranslatedContent` | A plain notice in `nl.json` and `en.json` |
| hreflang and lang | `i18n-google-localized-versions`, `i18n-wcag-3-1-1-language-of-page`, `i18n-wcag-3-1-2-language-of-parts` | Links both ways, absolute URLs, `x-default`. A sentence in another language gets its `lang` | A23 stays. `set-workflow.md`: `lang` on a sentence in another language |
| Search | `i18n-pagefind-multilingual` | One index for each `lang` | Site check A36 |
| Writing for translation | `i18n-ms-style-global-writing-tips`, `i18n-google-style-global-audience`, `i18n-w3c-text-expansion` | Short sentences, one term for one thing, no idioms, no text in images, month in words | `set-workflow.md`, "More than one language" |
| Translation state | `i18n-lunaria-tracking-and-starlight-config`, `i18n-docusaurus-i18n-crowdin` | A source commit after the translation makes it outdated, except a "typo" commit | `pagecheck_i18n.py`: PC-TRANS-STALE, PC-TRANS-MISSING, PC-TRANS-SOURCE |
| Order | `i18n-ms-globalization-localization-guidelines` | Freeze the terms, translate the UI strings, then the docs | `run-steps.md`, "A second language" |

## Rules of run 1 that were weighed again

- PC-CHILD-STEP stays an error. Reviewers A and B found the child pages good with it.
- The first draft of PC-CHILD-NEG fired on each question with "niet". On demo 3, 3 of the 4 hits were clear symptom questions. So the rule now fires only on a negated must or two negations.
- The caption "Ontwerp" on each design image was a word of the makers (review C). Now only the first design image of a page has a caption: "Voorbeeld".
- The small grey last line of a step hid a lettered choice (review A). It is gone.

## Not found or not used

The pages that failed are in `sources/run2-apple-and-others-failed.txt`. They are the Microsoft screenshot page (login), four NN/g pages (404), Material 3 roles (no text), and the Geist hex values. No source gave a number of glossary terms. The NN/g advice "at most 4 main tasks" is no hard limit here. The owner asked for one heading for each main topic.
