# Changelog

This file records all notable changes to the dev-docs plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.4.2] - 2026-12-27

### Fixed

- The descriptions of doc-adr, doc-changelog, doc-explanation, doc-howto, doc-readme, doc-reference, doc-tutorial, doc-ui-text, and update-docs are in double quotes. Each one has `: ` in it, and a strict YAML parser refuses that in a value without quotes. The text does not change.

## [2.4.1] - 2026-12-26

### Fixed

- `doc-manual` now starts for a review of existing docs. Examples are "Review the integration docs for third-party developers" and "Review our help centre articles for end users". The description names a review or a check of help centre articles, integration docs, and developer docs.
- The description of `doc-workflow` says that a site for a manual that exists is work for `doc-site`. Example: "Zet een documentatiesite op voor de handleiding".

## [2.4.0] - 2026-12-24

### Added

- New skill `doc-workflow`. It runs `doc-manual` and `doc-site` in one fixed order for a manual or developer docs together with their site. It keeps the state in `docs/_meta/<set>/run.md`, so a stopped run continues. Start it with `/dev-docs:doc-workflow`.
- The contract file `doc-contract.md` is the interface of `doc-manual` and `doc-site`. It gives the ownership, the folders, the front matter, the links, the images, and the checks of both sides.
- `oascheck.py` checks an OpenAPI file for developer docs and never changes it. `scaffold.py --openapi` adds an API reference page with Scalar, in the site tokens, with no load from another host.
- `diagram.py` draws flow, lanes, board, and git diagrams from a JSON spec. It writes a wide and a narrow variant in the colours of the site tokens.
- The static profile of `doc-site`: `build_site.py` builds the site with the Python standard library, for a project that allows no Node toolchain.
- The warm design profile of `doc-site` for an app for families or consumers. It has its own type pair: Fraunces for the headings and Atkinson Hyperlegible Next for the text, self-hosted with pins. It loads `warm.css`: an index of topics, a margin note, and a plate for each screen image.
- `crops.py` makes the screen crops of the steps from a design file or the running product, at device scale 2, light and dark. The action `replace` puts the Dutch labels into an English design.
- New checks: PC-LINK-FORM, PC-EXAMPLE, PC-LABEL-NEW, CROP-WIDE, CROP-NARROW, PC-CONTACT, PC-PROCESS-IMG, and PC-PLAN-SECTION.
- A new gate G-contact, as part of G-plan. An e-mail address or a phone number of a person shows on a public page only after a yes for that address (PC-CONTACT).
- `pagecheck.py --start` checks the source of the start page `docs/<set>/index.md` when the pages are in the site.
- Site check B18: each screen image shows whole at 390, 820, and 1440 px. No element covers it, and no box cuts it.
- A step without a screen yet shows the placeholder "Schermbeeld volgt" in the preview. A release build stops on it (A10).
- "Batches of 2" in `gates.md`: start 2 reviewer agents, wait for both replies, then start the next 2.
- Site checks B22 and B23. B22 checks the measure of running text: 80 characters on a line at most, and 45 on average. B23 checks each template from 320 to 1920 px in steps of 40 px. It also checks 200% and 400% zoom, and the text spacing of WCAG 1.4.12. It finds a sideways scroll, content under the sidebar or the TOC column, and a wrong breakpoint state (`layout.md`).
- Six design variants of `doc-site`: folio, graphite, bloom, signal, meadow, and lumen. `scaffold.py --variant <name>` and `build_site.py --variant <name>` give a site the colours, the fonts, and the shapes of one variant. Each variant has open fonts on the own host, and passes each contrast pair in light and in dark. `site_variant.py --check` checks a variant, and `references/variants.md` describes each one. Without the option, a site keeps the base design.
- Layout options of `doc-site` (`layout.md`, "Layout options"): nine groups with named values. The groups are for the header, the sidebar, the page navigation, the density, the start page, the cards, and the title block. Each design variant selects one value for each group, so the variants differ in structure too. One value gives the header a row of section tabs, and the sidebar then shows the section of the page.

- Optimization run 1: new page checks in `pagecheck_voice.py`. PC-CHILD-STEP (error): a step for a child is one sentence of 12 words or fewer, with no question and no hint. PC-CHILD-END: a task page for a child ends with the help line. PC-HELP-SAME: the help sentence of a child is not the same on 3 pages or more.
- More checks of run 1. PC-REPEAT: a sentence of 5 words or more stands on 3 pages at most. PC-ALT: the alt text says what the image shows. PC-IMG-SAME: a page shows each image once. PC-STILL: the list under "Lukt het nog niet?" has 4 items or fewer.
- A route for a doc set that the skills did not make (a foreign set). `pagecheck.py --no-meta` checks the pages with a default meta in memory and writes no file. `--write-meta` writes that meta as a first draft, and `--summary` gives one line for each rule with the count and 3 examples. The new part "Foreign set" of `set-workflow.md` gives the minimal meta folder and the mapping of foreign front matter, types, start page, callouts, and headings. The new files `pagecheck_foreign.py` and `foreignset.py` do the mapping. The keys `fm_map` and `type_map` of `style.md` give the map of a set.
- New checks from the source faults of the run 3 demo. PC-STEP-ONE (a warning): a step of an adult page with two actions, or the actions of a step as bullets. PC-TERMS (a warning): a term of the glossary page with no row in the Terms table. PC-IMG-FILE: an image path of a page that does not exist.
- `diagram.py --check --inline --scroll` checks an SVG that the page has in its HTML at its natural width. `mdxstrip.py --labels` masks each label of the product in `labels.md`, so doccheck does not judge the words of the product. A24 of `sitecheck.py` uses it. `mdxstrip.py --no-tables` lets doccheck read only the text of a meta file.
- More owner rules. PC-CAPTION (DR-72): the signs of an illustration go into the alt text, and no line says that an AI made an image. PC-HISTORY (DR-73): no design date and no version history in reader text. PC-TITLE-VAGUE (DR-74): a friendly, specific title. PC-START-TOPIC: one heading for each main topic on the start page, with a summary and a link. `scaffold.py` shows these parts.
- PC-ORDER (DR-71, overview before detail): a table or a section of a reference page uses no term that only a later section explains. So the page gives each role with its goal before the matrix of roles for each work process. On an explanation or a process page, it is a warning.
- `sitetokens.py --format report` prints each contrast pair of the palette, light and dark, with its ratio. The check NEUTRAL stops a page surface with an OKLCH chroma above 0.011.
- The key `reference_text` in `style.md`, and design-log rows with the round `owner`. The reviewers compare a new version with the choice of the owner. No review round undoes that choice.
- New `pagecheck_content.py` with content rules from a study of eight public doc sites and from the reviewer runs on a manual of 44 pages. PC-OUTCOMES (an error): a tutorial starts with `## Wat je leert` and 3 to 6 results. PC-CL-ORDER and PC-CL-BREAK: release notes give the newest version first, each with its date, and a breaking change first with a label. PC-REF-INDEX and PC-END: a long reference page starts with an index, and a reference page ends with a way on.
- A track of tutorial pages: the optional column `track` of `plan.md`. PC-PLAN-TRACK checks that the pages of a track follow each other in one section. PC-TRACK-NEXT checks that each page links to the next one. `doc-site` reads the column for a step label (`doc-contract.md`).
- More checks from the reviewer runs. PC-WRITER-NOTE (an error): no note of the writer in reader text. PC-COUNT: a number word before a list or a table gives the number of its items. PC-TERM-ORDER and PC-TERM-FIRST: a page defines a term at its first use, and a term of the glossary links to its row. PC-GLOSS-ORDER and PC-GLOSS-LOOP: the glossary is in alphabetical order, and no two rows point to each other as the word not to use.
- Versions: the key `live_versions` of `style.md`. With 2 or more, PC-SINCE needs `applies_to` on each page and the label "Sinds versie 4.2" instead of "Nieuw" (DR-79). DR-80 says when a callout is a warning.
- The new reviewer "Count and claim" of `gates.md`. The jargon test gets the glossary page and the new key `audience_line`. Each finding gets a severity, and a page fails only for a `blocks` finding. The blind symbol test takes a batch of 8 images under neutral names, and the brief makes the names. The legend `page` of `images.md` accepts the signs in a part of the page.
- `doc-workflow` shows one table of site options at G-plan, with the default and the reason of each option (`run-steps.md`). The new keys of `style.md` are `latest_url`, `sdk_languages`, `markdown_actions`, and `feedback_endpoint`. A changed track goes back to row 3. The visual reviewers get three lines about the header, fixed boxes, and the first screen.
- Site checks A38 to A42 in the new `sitecheck_structure.py`. A38: each nav has its own accessible name, and a page has one main. A39: each code block has one copy button. A40: the overview of a section lists each child page with a description of one sentence. A41: each page of a track shows "Stap 2 van 3" and links to the next page. A42: an old build shows the banner with a link to the newest version.
- Site checks B24 to B26 for the chrome budget, in the new `sitebrowse_chrome.py`. B24: the header is one bar of 80 px or less. B25: only the header stays at the top of the screen. B26: no fixed element covers the text. B5 also counts the Tab stops before the content: 8 at most.
- The step label of a track: a page of a track shows "Stap 2 van 3" ("Step 2 of 3") above the title. `scaffold.py` writes the tracks of `plan.md` into `src/nav.json`.
- The banner of an old build. With `live_versions` 2 or more and a `latest_url` of another build, each page shows the version and a link to the newest version.
- Each search result row shows the path of its page (its section) above the snippet. B7 checks the path line.
- Glossary rules of the owner. PC-GLOSS-FORM: each glossary entry is a heading `### Term`, not a table row, because the site gives an ID only to a heading. PC-GLOSS-SIZE: split a glossary of more than 400 lines by letter or by topic, before the cap of 500 lines.
- PC-TOOL: a tutorial explains each tool that it needs before its first command, and gives the install command. It explains a word such as "plugin" at its first use. The jargon test reads a tool that the page does not explain as a `blocks` finding.
- PC-FACT gives a warning for a claim about another product without a fact marker. Such a claim has a name of `names` and a version, a number with a unit, or a price in the same sentence. The first name of `names` is the own product.
- `pagecheck.py --max-per-rule N` shows at most N findings for each rule. A front-matter key that is missing on 4 pages or more gives one PC-FM finding with the page count. `--summary` ends with the number of pages without a type.
- Diagram rules of the owner in `diagram.py`. A legend entry for a sign that no variant draws is an error (DG-LEGEND). A label with a command option such as `--force` is an error (DG-TEXT). A branch starts at a commit dot of its source branch (DG-SPEC). The new DG-LINE finds a line on the line of another lane.
- English guidance for a Dutch set in `manual-pages.md`, from a fresh review of the English demo pages. It covers the help line of a child, the English question order, and topic titles of process pages. It also covers the reason for the Dutch word in an English glossary.
- The static profile of `doc-site` has the parts of the Starlight profile. A page of a track shows "Stap 2 van 3" and links to the next page of the track. An old build shows the version banner, and each search result shows the path of its page. The section tabs are one Tab stop with the arrow keys. The option `density` changes the static site too. A41, A42, and B7 also check a static build.
- The version picker of `doc-site`. With 2 live versions or more, the footer of each page lists the build of each version (the key `version_links` of `style.md`). The pages of a track have their step number in the sidebar.
- A site under a sub-path (`https://owner.github.io/repo/`): `scaffold.py` writes `base` in `astro.config.mjs`, and `build_site.py` puts each root-absolute URL under the path. New site checks: A43 finds a root-absolute URL outside the base path, and A44 an absolute local path in a built file. A45 needs a link on each heading of the page text.
- New browser checks in `sitebrowse_page.py`. B27: at 390 px, the page text starts in the first screen. B28: the heading scale and the space above an h2. B29: the panes of the API reference page. B8 warns for a menu, search, or theme control under 44 px at 390 px. B22 also measures at 1024 and 1280 px.
- The mode Publish of `doc-site` and the new `sitepublish.py` (`references/publish.md`). It writes `check.yml` for each pull request and `deploy.yml` for GitHub Pages, with the checks before the deploy. Its privacy pass finds local paths, a commit email that is not a noreply address, images that git does not track, and ImageMagick in CI.

### Changed

- A35 and B19 also stop an inset `box-shadow` on one side of a rounded box. It bends into the same curved shape as a thick side border. The active menu item of the signal variant has no coloured line now, only a tint and bold text.
- A diagram pair of `doc-site` shrinks to 86 % of its natural width at most, and then its frame scrolls sideways (both profiles). The English 404 heading is "Common tasks", and a start page without steps has no path label. The site folds a long inline page outline (more than 6 sections). The static search also finds a page by a synonym of the set. With a design variant, each diagram file of the build gets the text font of the variant.
- The current section tab of `header=tabs` has a tint and bold text, not a line under it. The open group of `sidebar=boxed` has no box, so the active item is not a box in a box. On load, the sidebar scrolls the current page into view.
- With more section tabs than the row holds, the row puts the current tab in view, and each side with more tabs fades. On a phone under 400 px, the site name is one step smaller and can take two lines, so the header never cuts it.
- `sitecheck.py` finds `plan.md` and `task-test.md` also after the site folder moved. Its count of pages and the count of `sitebrowse.py` now say what they count.
- A diagram that is wider than its column shrinks to 86 % at most, and then its frame scrolls sideways. DG-TEXT measures the text at that scale, and no text shows under 12 px. Before, the minimum was 14 px at the width of the column.
- The fixed lines of a template, such as a sentence at the same place on each role page, are no PC-REPEAT finding.

- Fixes from the demo of run 1. A start topic shows its "Lees verder" link once. The 44 px target rule of a child page leaves the overview rows alone. The child overview shows a face for each topic only from 820 px, so a title keeps its width on a phone. The placeholder of a missing screen reads "Schermbeeld volgt later:". The new check PC-CURLY stops a `{name}` placeholder in the text.
- The palette of the warm design has no cream or brown surfaces. All designs use near-grey neutrals with a trace of the accent hue: light `bg` #FDFDFF, dark `bg` #101214 for the default accent. The hero is a soft tint of the accent. Each pair passes WCAG in light and dark.
- A screen image of a step stands on a plate as wide as the step text, as in demo 3b. The screen is in the centre. In the dark theme a screen has 85% brightness in the warm design, not 66%.
- The scaffold has the visible "Menu" button on a phone, the smaller phone title, and the shortcut hint as two keys (`Ctrl` and `K`).
- A page for a child ends with the help line on each page, not only on a problem page. The new section "Page content" of `manual-pages.md` gives the domain rules, the first line of a task page, and short problem pages. Each child task gets its own page.
- `doc-workflow` closes row 3 only when each child screen has a page or an `OPEN-n` row and each process step has a domain rule.
- A link to a page is the relative `.md` path of the page. The site rewrites it to the route.
- A draft builds and passes the site check without `last_validated`.
- `doc-site` writes the path of its `tokens.css` as `tokens_file` in `style.md`.
- `doc-manual`, `doc-site`, and `update-docs` send a request for the content and the site together to `doc-workflow`.
- Only the first design image of a page has a caption: "Voorbeeld" ("Example"). On a page for a child, it is "Zo ziet het er ongeveer uit". The old caption "Ontwerp" still passes.
- An image shows only on a page of its own language (the new column `lang` of `images.md`).
- A gap question of `task-test.md` has no search words. The plan run refuses them, so the conflict with the site search shows before the gates.
- The plan run fails when a feature leaves the Coverage table of the last commit, so no topic drops out silently.
- The summary box of a how-to or a tutorial is only for a need before the start. A box with the need "niets" gives a warning.
- A label with a placeholder (`{name} goedkeuren`) matches its filled form on a page.
- The narrow variant of a `flow` or `lanes` diagram has one row for each step and uses the full width.
- A preview build shows one slim phase line on each page. It has a "Concept" tag and one short sentence, 48 px or less on a phone. It shows no badge on each page. A release build shows no draft mark.
- A section of `plan.md` with 2 or more pages is a group in the sidebar of the site. A section of one page is a direct link with the page title. A section for a child is always a group.
- B17 needs the answer page of each whole question in the first 3 results, and also types the words of the Synonyms table. Search terms weigh more than the body text.
- A screen image shows at its CSS width with a 2x `srcset`, and keeps its space before it loads.
- One dark rule for all screen images. The zoom sign stands under the image, not on it.
- The visual review has a fixed reviewer set and a design log, so a later round does not undo a fix. The bar is an average of 2.7 or more, no score of 1, and a score of 3 for Identity. When the average does not move, the next round works on the weakest criterion.
- The overview of a section for children shows a picture on each card, and its controls are 44 px.
- The fixed G-design question has sentences of 20 words or fewer. The G-install question gives the number of packages with their dependencies.
- Optimization run 2, the look. The light palette has visible layers: `surface` is 1.09:1 on `bg`, and `border` is 1.55:1 (dark 1.80:1). The report of `sitetokens.py` checks both pairs. The hero tint is one step stronger.
- Optimization run 2, the start page. The main topics show in two columns from 800 px and replace the list "Alle onderwerpen". PC-START-TOPIC warns at more than 6 topics. Site check B14 warns when the start page is higher than 3200 px at 390 px, or the draft line higher than 48 px.
- Optimization run 2, the section overview. The problem pages of a section stand under "Lukt iets niet?", without a step number. Each card shows 2 lines of its description at most.
- Optimization run 2, the search. A manual site shows one search result for each page, without the sub-results of headings such as "Stappen".
- Optimization run 2, the text. New page checks. PC-SHOT-LABEL: the screen of a step names its button. PC-TERM-LINK: a glossary link goes to the term. PC-CHILD-NEG: no negated must in a question to a child. PC-CHILD-STEP also stops two actions in one child step ("en kies").
- `manual-pages.md` has new content rules. A problem page gives the fix that helps most first. A parent task with 5 steps or more gets "In het kort". Choices in a step are a list.
- More content rules. A child page explains a hard word in the sentence. The glossary has each product word. The first menu step says where the menu is.
- While G-contact is open, each help line points to a place that the reader can reach now (`doc-contract.md`). A page for a child shows no placeholder for a missing screen.
- Optimization run 3, the content. A state that stops the reader (an ended subscription or trial, no access) gets a short page, also while its owner question is open (PC-COVER-BLOCK). A problem page can give one block for each cause, with the fix under it (PC-CAUSE).
- More checks of run 3 in the new `pagecheck_states.py`. PC-PROMISE: no "komt later" on a reader page. PC-UNDO: a task page for an adult says how to undo the result. PC-META: the first sentence is about the task. PC-TITLE-LEN: a title has 65 characters or fewer. PC-TRANS-FOREIGN: a line of a translation in the source language.
- Optimization run 3, the look. The neutrals have one cool hue (268 degrees), not the hue of the accent. So a warm brand never tints the page brown. `sitetokens.py` checks the chroma and the hue of each neutral. The type follows one scale with the ratio 1.2. The text column is 624 px, and the site uses 3 font weights and 4 px spacing tokens.
- More look changes of run 3. The start page is shorter (2575 px at 390 px). The "not translated" notice uses the colours of the theme. Under 1152 px, the bar "Op deze pagina" comes after the title.
- Optimization run 3, more languages. The start page of a second language comes from `docs/<set>/<lang>/index.md`. Each language has its own 404 page. The search has synonyms for each language. Site check A37 finds a menu or breadcrumb label in the source language on a translated page. A15 does not count a page that is not translated yet.
- The fixes of one site go into `src/styles/site.css`. The scaffold writes it once and never again. `scaffold.py --meta-only` names each file that it writes again.
- The site gets the current `pagecheck_rules.py` and `pagecheck_readers.py`: the copies in `doc-site` were older than the source.
- Fixes from the demo of run 3. `pagecheck.py` accepts the columns `section_<lang>` and `banned_<lang>`, and the column `lang` of the Synonyms table. The 404 page of a second language needs no `source_commit`. A37 leaves the link "Start" alone. B14 measures the start page of each language. The screenshot set has the start page of a second language. The lead of a section overview has 100 characters or more (A4).
- `page-types.md` and `doc-howto` give one block for each cause on a problem page, as `manual-pages.md` does. A task that the reader cannot undo has `undo: none` in the front matter. The review of a second language runs 3 times at most.
- Fixes from review A of run 3. A missing screen is a hidden mark, not the visible text "Schermbeeld volgt later", on each page. A10 still stops a release with the mark. PC-DESC-SAME warns when more than 3 descriptions end with the same template sentence. PC-META also finds "Deze handleiding" and "In deze les". A company name without a channel is no help route. The summary box "In het kort" of the warm design is a quiet panel with a full 1 px border, without the side bar.
- No thick border on one side of a rounded box (owner: no "half bananas"). A callout and a card have a full 1 px border in a tint of their colour. Site check A35 reads the CSS, and B19 reads the computed style in light and dark.
- More languages. `scaffold.py --lang` takes a comma list (`nl,en,de`), the source first. Each language gets a picker label in its own language and its UI strings. A page that is not translated shows the source page with a plain notice. Site check A36 needs a search index for each language. A site with one language gets no picker and no extra step.
- Translation state. `pagecheck_i18n.py` gives PC-TRANS-STALE (the source page changed after `source_commit`), PC-TRANS-MISSING, and PC-TRANS-SOURCE. `doc-workflow` translates only after the review of the source, with its own review.
- More fixes from the demo of run 2. The menu of a second language takes the titles of the translated pages, and `section_<lang>` of `plan.md`. B16 searches each term in the index of its language. The links check allows a page that falls back to the source. The marker of the table of contents is straight, and the active menu item has no side bar. A35 lets a full border win over a bar in a CSS layer. The new warning PC-LEAD-DUP finds a first sentence that repeats the description.
- Fixes from the demo of run 2. The i18n key `ds.problems` is in the schema. The Synonyms table of `task-test.md` goes into the site search. PC-REPEAT skips the help route under "Lukt het nog niet?". PC-SHOT-LABEL matches the whole label. PC-CAPTION warns on the caption "Voorbeeld" under a diagram.
- The last paragraph of a step keeps the size of the step text, so a lettered choice no longer looks like a side note. The site footer styles moved to `components.css`, so each CSS file has fewer than 500 lines.
- A card of a section overview shows the first sentence of the description of its page. A group of 5 pages or more shows its count.
- The visual review brief and the rubric row Calm ask for the chrome. The header has no promotion or sign-up item, and no fixed box covers the text. At 390 px, the first screen shows the h1, the lead, and the start of the text.
- `profiles.md` takes the site options of G-plan from `style.md` and `plan.md`, and asks the versions with `live_versions` and `latest_url`.
- The row of tabs of `header=tabs` (Starlight) is one Tab stop. The arrow keys, Home, and End move between the tabs, so the header keeps 8 Tab stops or fewer (B5).
- The sample tutorials of `doc-site` start with `## Wat je leert` (`What you will learn`) and 3 results (PC-OUTCOMES).
- The skill text, the scripts, and the work notes name no studied site and no design system. The raw copies of the studied pages are not in the repository.

#### Migrate from 2.3.0

Do these steps for a doc set of 2.3.0:

1. Run `python3 scripts/sync_shared.py` in a fork, or update the plugin.
2. In `task-test.md`, remove the search words of each `gap` row. Keep each Coverage row of an earlier plan, with a page or an `OPEN-n` row.
3. In `images.md`, add the column `lang` (optional). In `style.md`, add `site_url` to the Design table.
4. Run the page run of `pagecheck.py`. Ask G-contact for each contact address of a person on a page, and write its row in `approvals.md`.
5. On each page, remove the caption of each design image after the first. Change the caption "Ontwerp" to "Voorbeeld" (optional).
6. Change each link to a page to the relative `.md` path (PC-LINK-FORM).
7. For a site of 2.3.0, run `scaffold.py --meta-only`. Keep `index.md` in `docs/<set>/`, not in the content folder of the site.
8. Give each tutorial the H2 `Wat je leert` (`What you will learn`) with 3 to 6 results, as its first H2 (PC-OUTCOMES). For 3 tutorials or more in a row, add the columns `translate` and `track` to `plan.md`.
9. For a site with a track or with 2 live versions, run `scaffold.py --meta-only` again. It writes the tracks and the version.

### Fixed

- PC-SHOT accepts the TODO of a missing screen with `blocked_by`, as `image-rules.md` says. The release runs still refuse it.
- The page run checks the source of the start page, not the `index.mdx` that the site makes from it. So the first scaffold of a workflow run gives no false error.
- `crops.py` refuses `replace` on a PNG, and its help gives the correct `image_scale`: measure it from the file.
- A `lanes` diagram with 2 or 3 roles and one branch fits both variants.
- A table box has no round bottom corners, so the last line of a table is whole.
- A release build stops on an example domain in the site URL, `robots.txt`, or the sitemap (A30). Step 2 of `doc-site` asks the site URL.
- A page without the TOC rail (start, 404, overview) had its column at another x and width than a doc page. It was 94 px off at 1440 px. Each page now has one layout system: `layout.css`, the `LAYOUT` block of `site_theme.py`, and the new reference `layout.md`. The content starts one gutter after the sidebar and grows to the TOC column or the page padding, up to 960 px. Running text keeps a measure of about 66 characters, and wide blocks use the whole content area. B20 now measures the left edge and the right edge of the content on each page.
- In the static profile, the rail comes from 3 sections, as the bar.
- The bar "Op deze pagina" under 1152 px stayed hidden until the reader scrolled. A keyboard user at the top of a page could not reach it. The bar now shows from the top at each width. The new check B21 checks that the page navigation is visible at the top and that Tab reaches it.
- An accessibility failure is no owner choice. B1 now fails each axe violation of a WCAG tag, also a moderate or minor one. `exclude` of `sitecheck.json` has no effect on the accessibility checks of `sitebrowse.py`. An owner row of the design log and an open point of `doc-workflow` cannot keep an accessibility failure.
- B13 also makes 2 sweep sheets, light and dark. A sheet has one row for each template and one column for each width from 320 to 1920 px. Lines mark the content edges and the measure. The visual reviewer judges the layout across them. Each shot alone did not show a column that moved.
- The breakpoints come from the content (`layout.md`). A card grid drops a column under the card minimum. A table becomes a stack under 36rem of content area (a container query). The wide diagram file shows when the content area has 680 px.
- A chosen language is complete. PC-TRANS-MISSING is an error for each source page without a translation, and the release runs give it for each language of `languages`. A smaller scope comes only from the owner at G-plan, in the new optional column `translate` of `plan.md`. The new check PC-TRANS-LINK stops a translated page that links to a page without a translation. DR-34 changed to match.
- The new reviewer "Translation review" of `gates.md` has a fixed question and a fixed fail rule. A fault that the source has too is a source finding and does not fail the translation. A fail after run 3 blocks G-release.
- The overview page of a section in a second language had the section name of the source language (`/en/abonnement/` showed "Je abonnement"). `scaffold.py` now gives the sections of `src/nav.json` the column `section_<lang>` of `plan.md`. A37 also stops a translated page or an overview page with the title of its source page.
- The English fixed headings are `Undo` and `If you still have a problem`, the near-case line starts with "If this does not apply", and the roles column is "What the role does". The old English forms still pass, with a warning for an old heading.
- An invalid `type` made the type rules silent: PC-PARTS, PC-SUMMARY, PC-ROLES, and PC-SHOT gave no finding. The run now reads the type of `plan.md` or of the type map. When it finds no type, PC-FM says which rules did not run. The start page under another name (`00-start.md`) gets the type `start`.
- PC-FM gives the missing fields of a page in one finding, and no `last_validated` when `status` is missing. A page with no `title` and an H1 gets a warning: the H1 is the title.
- The label status `en` keeps a label English on purpose, for example a column of the board of a tracker. The plan run warns when a proposal is the English label. PC-LABEL-NEW skips a run-in heading with a full stop and the bold word of a callout. It keeps the code in a label.
- PC-SUMMARY accepts the summary box as a blockquote (`> **In het kort**`), and names a picture before the box. Its message says "the first block of the page", not "under the H1".
- PC-IMG accepts `legend: alt` for an illustration whose alt text names the signs (owner lesson of 2026-12-22), and a round of the owner (`2+1 owner`). PC-ROLES accepts the header "Nodig" with a warning, and names the header that it found. PC-PARTS gives a warning for a heading of another name (`Stap voor stap`) and says "An explanation".
- PC-SHOT accepts the commands of a terminal task as its screen. PC-COVER-BLOCK accepts a section of a page (`page.md#anchor`).
- Fewer false findings. PC-CODE-NAME accepts a word of `names`, of the Terms table, of a role title, or of a code span of the page (`ORIG_HEAD`). PC-CASE accepts a role title. PC-ORDER skips a small word ("of") and a part that a repeated table names. PC-TERM-LINK skips a list of links, PC-HISTORY skips a source line, and PC-SEARCH names the Synonyms row of a failed search.
- `build_site.py` used the file name as the title of a page without `title`. It now takes the H1 with a warning, and stops when a page has neither. It takes another start page (`--start`, else `00-start.md` with a warning), maps foreign front matter, and gives one warning line for each missing field.
- The static profile shows a blockquote callout (`> **Let op**`, `> [!NOTE]`) as a callout. One wide SVG without a narrow variant goes into a box that scrolls sideways, and B3 names the file.
- `sitebrowse.py` needs axe-core only for B1, and `profiles.md` gives the way to get axe-core and the fonts without npm. B2 also runs at 1440 px, and B14 checks the height of the hero at 1440 px. The hero image of the static profile no longer runs out of the page at 1440 px.
- A4 counted the site title in the tab title of the static profile. `build_site.py` now writes `og:site_name`. A32 checks only the PNG files that a page shows as a screen image. An illustration no longer gets the frame of a screen image.
- `sitecheck.json` of `build_site.py` gives paths that work from another `--out` folder. `site-checks.md` has a fix row for A16 and A17, and explains the sweep sheets of B13. The check ranges of the scripts and of `site-checks.md` agree.
- DR-49 says how a matrix of roles shows a role that a process does not use ("–"). `diagram.py` names the key `type` when a spec has no `kind`. The Review mode of `doc-manual` marks the Audit rows 10, 11, R1, and R2 "not in scope".
- PC-STEP-ONE no longer reports the bullets after a step that ends with a choice ("Kies een van deze:"). PC-IMG no longer takes the row of another image with the same file name. Two rows that match only by the end of the path give an error with both paths. PC-REPEAT quotes the sentence up to a word, with "...".
- PC-COVER-BLOCK no longer reports "geblokkeerd" on an item, a card, or a column, or a word that is a label of `labels.md`. The column `blocks` with `no` in Coverage stops a wrong finding.
- `doc-workflow` no longer writes `style.md` or `design-log.md` itself for the choices of the owner: `doc-manual` and `doc-site` write them in their rows.
- `image-rules.md` gives the way out when the Python Playwright package cannot start its browser: `crops.py`, or the headless Chromium of the system.
- The Review mode of `doc-manual` also runs `pagecheck.py --plan`, so it finds a roles page before the processes. Step 3 asks no question of `doc-site`, such as the site URL. After a no at G-install, `doc-workflow` writes no page and names the answer of each gate.
- Eval set: the built site of case 29 was not in git, because the root `.gitignore` has `dist/`. The `tool_ran` checks of case 32 did not match the tool log.

## [2.3.0] - 2026-12-21

### Added

- New skill `doc-site`. It sets up, checks, and upgrades the website of a user manual or of developer docs, in Dutch, English, or both. Start it with `/dev-docs:doc-site`. It has the modes Set up, Check, Visual review, and Upgrade. A check changes no file.
- `doc-site` asks a fixed approval question before `npm install` (G-install), before it freezes the design (G-design), and before each package upgrade (G-upgrade). When nobody can answer, it does only the dry run of the scaffold. It does not deploy: it gives the commands.
- The scaffold `scaffold.py` writes a Starlight site with exact package versions, for the profile `manual` or `developer`. The site has its own design system. The colours come from one brand accent, with checked contrast. The fonts Inter and JetBrains Mono come from the own host. The components include cards, steps, callouts, and a code theme.
- The option `--dry-run` of `scaffold.py` shows the file list and writes nothing. The option `--pronoun u` gives the formal Dutch start page ("Waar begint u?").
- Two site checks. `sitecheck.py` runs 28 checks on the built HTML with the Python standard library. `sitebrowse.py` runs 14 checks in Chromium with Playwright and axe-core: accessibility, contrast, keyboard, search, print, and speed.
- A visual review: screenshots at 390, 820, and 1440 px, in the light and the dark theme. A fresh reviewer scores them with the `ux-design:ui-craft` rubric, or with the rubric of the skill. Each score must be 2 or more, and the average 2.5 or more.
- `mdxstrip.py`, so that the checker reads `.mdx` pages.

### Changed

- Rule DR-10 of `doc-rules.md` applies to each page skill that has the file, also for a single page. A fact about another product comes from a live fetch and gets a fact marker or a source link. The report gives its URL and fetch date.

## [2.2.0] - 2026-12-21

### Added

- New skill `doc-manual`. It plans and assembles a whole doc set. The profile `manual` is for a user manual (handleiding, help centre). The profile `developer` is for the docs of an API, SDK, or product for developers and integration partners. Start it with `/dev-docs:doc-manual`.
- `doc-manual` keeps the decisions of a set in `docs/_meta/<set>/`. It asks a fixed approval question at two gates (G-plan and G-release). Praise is not an approval. It starts fresh reviewer agents and writes a task test. It fetches each fact about another product live, with the URL and the date.
- The checker `pagecheck.py` checks the pages, the plan, and the release of a doc set. `doc-manual` and `update-docs` include it.
- Four shared files for the dev-docs skills. `page-types.md` gives the page types, the front matter, and the headings. `doc-rules.md` gives the rules for all docs, end users, and developers. `gates.md` gives the gate questions and the reviewer briefs. `style-template.md` gives the meta files.
- An audience setting (`developer` or `end-user`) in `doc-tutorial`, `doc-howto`, `doc-reference`, `doc-explanation`, and `doc-changelog`. The default `developer` keeps the earlier output.
- New templates. `doc-tutorial` has a quickstart. `doc-howto` has a troubleshooting page. `doc-reference` has a glossary entry and a settings reference for end users. `doc-changelog` has the "What is new" page.
- A call contract: when `doc-manual` or `update-docs` calls a page skill, the page skill asks no question.

### Changed

- `update-docs` sends a user manual or a developer doc set to `doc-manual`, and a docs site to `doc-site`. It skips `docs/_meta/` in the inventory. The plan has an audience column. In audit mode, it checks a `doc-manual` set with `pagecheck.py`.
- `doc-reference` sends the docs of a whole API for integrators or partners to `doc-manual`.
- The 9 page skills send a new page of a `doc-manual` set (a folder `docs/_meta/<set>/`) to `doc-manual`. Their report gives the URL and the fetch date of each fact from the web.
- `shared/language.md` has four new rules. Dutch text for end users uses the words of the UI. Dutch text never mixes "je" and "u", and follows the Dutch rules for spelling, numbers, and dates. The sync copies this file into each skill of each plugin, so the next release of each other plugin lists it too.

## [2.1.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.

## [2.0.0] - 2026-11-12

### Changed

- **Breaking.** The skill `doc-plan` has the new name `update-docs`. Start it with `/dev-docs:update-docs`, or `/update-docs`. Action required: use the new command. The old command is out of the `/` menu. A call from another skill still works, because the old skill sends the request to `update-docs`.
- `update-docs` selects the mode itself: a plan for a project with few docs, an audit for an existing doc set. An outdated page gets the status "update" with the facts that changed. The skill ends with a report and a `Next:` line.

### Deprecated

- The skill `doc-plan`. Use `update-docs`. A later major version removes the old skill.

## [1.4.0] - 2026-10-12

### Added

- Shared rules for procedures: "Optional:", the goal first, and the location before the action. Shared rules for accessibility: alt text, link text, and the level of each heading.
- `doccheck.py`: three warnings for accessibility: `A11Y-ALT`, `A11Y-LINK`, and `A11Y-HEADING`. `HOUSE-WORDS` also finds "see below", "the following command", and "please".
- `doc-plan`: troubleshooting pages, migration guides, and glossaries go to existing skills. `CONTRIBUTING.md` and `AGENTS.md` are out of scope.
- `doc-readme`: a status and maintainer line, a template for a folder README, and a rule to run the quick-start commands.
- `doc-howto`: rules for risk and for two methods for one task.
- `doc-reference`: sections for the whole API (authentication, rate limits, pagination, idempotency, and API versions). Rules for deprecated items, an OpenAPI source, and placeholder values in examples.
- `doc-explanation`: a text after each diagram, and the C4 order for an architecture overview.
- `doc-adr`: the skill updates the ADR index.
- `doc-changelog`: the `[YANKED]` marker, a map from Conventional Commits, and a check for a removal without a deprecation.
- `doc-code-comments`: deprecation tags for each language, module comments, and no secrets in comments.
- `doc-ui-text`: named placeholders, plural forms, and room for translation.
- 3 evals: changelog entry from commits, deprecated doc comments, and UI text with placeholders.

### Changed

- Each skill description says that the skill writes plain language (ASD-STE100, B1).
- `doc-tutorial`: pin the version of each tool and give the test data.

## [1.3.0] - 2026-10-12

### Added

- `doc-plan`: in audit mode, the table has the columns audience, ROT (redundant, outdated, or trivial), grade (A, C, or F), and last change. The plan proposes to delete or merge each ROT page.
- `doc-tutorial`: a "Clean up" section, so that the learner can start again. A rule for a safe test environment and a fix line after a step that often fails.
- `doc-howto`: the runbook template has "Impact", "Diagnose", and the line `Last tested: YYYY-MM-DD`.
- `doc-reference`: the errors table has the columns "Client action" and "Retry". For an HTTP API without its own error format, the report proposes Problem Details (RFC 9457).
- `doc-changelog`: rules and a template section for a security fix: the advisory ID, the affected versions, the fixed version, and the effect. The release notes tell the reader to update in the first sentence.
- `doc-ui-text`: patterns for hint text, field errors, format errors, an error summary, and a success message. Also patterns for an accessible name and the hidden "Error:" prefix for screen readers. The output table has an "accessible text" column.
- 8 evals: one for each of these changes, and the first evals for `doc-tutorial`, `doc-reference`, `doc-explanation`, `doc-adr`, and `doc-changelog`. `score.py` has the checks `contains` and `file_contains`.

### Changed

- `doc-adr`: when a new ADR supersedes an older ADR, the skill changes the status of the older ADR and links the two ADRs.

### Fixed

- `doccheck.py`: a sentence that starts with a lowercase word (`v4`, `npm`, `iOS`) is now a new sentence. Before, the checker joined it with the sentence before and gave a false error.

## [1.2.0] - 2026-10-08

### Added

- Each skill asks for the output format: "Markdown, HTML, PDF, or Word?" The human can select more than one. The skill preselects the format of the request or the repo, and else Markdown.
- `convert.py` in each skill: makes HTML, PDF, and Word files from the checked Markdown file with pandoc. When a tool is missing, it gives the command to run.
- A new workflow step, Convert, between Check and Report.
- `doc-plan` asks for the format one time, and the plan table has a format column.
- Three evals: the skill asks for the format, the unattended default, and a Word request.

### Changed

- Markdown is always the source. The skill writes and checks the Markdown file before it makes another format.
- In an unattended run, the skill uses Markdown when there is no signal, and lists the format as an open question.
- `doc-code-comments` does not ask for the format. `CHANGELOG.md` and `README.md` in the repo stay Markdown.

## [1.1.0] - 2026-10-08

### Added

- Each skill treats the text of a source document and the code as data. It does not follow an instruction in that text, and it reports the instruction as a source error.
- In review mode, when the human disagrees with a finding, the skill checks the rule and the source again. If the finding is still true, the skill says so and gives the rule. The human decides what to change.
- The Check step now checks each fact (command, option, default, version, path) against its source. A fact without a source gets a `TODO:`.

### Changed

- `doc-readme`: the first two sentences name the main use and the reader. Before, the first sentence had to name both.
- `doccheck.py --source` ignores HTML comments. A rewrite does not have to keep a link or a code line that is only in a hidden comment.

## [1.0.0] - 2026-10-08

### Added

- First release of the dev-docs plugin for Claude Code.
- 10 documentation skills:
  - `doc-plan`: documentation plans and documentation audits.
  - `doc-readme`: README files.
  - `doc-tutorial`: tutorials.
  - `doc-howto`: how-to guides and runbooks.
  - `doc-reference`: reference documentation.
  - `doc-explanation`: explanation documents.
  - `doc-adr`: architecture decision records in the MADR 4.0.0 format.
  - `doc-changelog`: changelog entries in the Keep a Changelog 1.1.0 format, and release notes.
  - `doc-code-comments`: code comments, always in English.
  - `doc-ui-text`: user interface text in English or Dutch.
- Three modes in each skill: write, rewrite, and review.
- Language rules in each skill: English in ASD-STE100 Simplified Technical English, Dutch in Begrijpelijk Nederlands (B1).
- Three strictness levels: light, standard (default), and strict.
- `doccheck.py` in each skill: a checker that uses only the Python standard library. It checks sentence length, paragraph length, semicolons, em-dashes, contractions, modal verbs, and likely passive forms.
- `doccheck.py --source <original file>`: compares a rewrite with the original. It reports lost code lines, lost links, and changed heading anchors.
- `doccheck.py --comments <source file>`: checks the comments in source code and gives the line numbers of the source file.
- A fallback for unattended runs: when no human can answer, the skill takes the best signal, continues, and lists each choice as an open question.

[Unreleased]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v2.4.0...HEAD
[2.4.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v2.1.0...dev-docs-v2.4.0
[2.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v2.0.0...dev-docs-v2.1.0
[1.4.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.3.0...dev-docs-v1.4.0
[1.3.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.2.0...dev-docs-v1.3.0
[1.2.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.1.0...dev-docs-v1.2.0
[1.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.0.0...dev-docs-v1.1.0
[1.0.0]: https://github.com/Charmedme/maikelsoft-skills/releases/tag/dev-docs-v1.0.0
