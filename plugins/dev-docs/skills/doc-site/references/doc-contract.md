# Doc contract

This file is the interface between the two skills of a doc set. `doc-manual` owns the content. `doc-site` owns the site. Each skill reads this file, and each checker follows it. When a rule here changes, change the checkers of both sides and their tests.

## Contents

- Ownership
- Folders
- Status
- Front matter
- Page types
- Titles
- Links
- Images
- Example data
- Contact data
- Meta files that the site reads
- Checks on both sides

## Ownership

| Part | Owner | The other skill |
|---|---|---|
| The plan, the page text (through the page skills), the labels, the facts, and the terms | `doc-manual` | `doc-site` reads them and never changes them |
| The images as content: which screen, what it shows, the crop spec, the caption, and the alt text | `doc-manual` | `doc-site` shows them |
| The content checks: `pagecheck.py`, the task test, and the reviewers of the text | `doc-manual` | `doc-site` runs the page run, and gives each finding to `doc-manual` |
| The scaffold, the design system, the theme, the navigation from `plan.md`, the content schema, the link and image rendering, the search, and the build | `doc-site` | `doc-manual` never decides about them |
| The site checks, the visual review, and the upgrade | `doc-site` | `doc-manual` fixes a finding in the page text |

A finding goes to the owner of its part. A site fix never changes a page. A page fix never changes the site.

- `doc-workflow` runs the two skills in one order. It owns no part, and it sends each finding to its owner.
- The page skills write the page text for `doc-manual`. They do not read this file. `page-types.md` has a copy of the front matter table and the rules for titles and links. `doc-manual` checks each page that a page skill returns.

## Folders

- The pages are in the content folder: `docs/<set>/`, or `src/content/docs/` of the site after `doc-site` set up the site. `<set>` is `manual` or `developer`.
- The meta files are in `docs/_meta/<set>/`.
- The images of the pages are in `img/` of the content folder.
- The source of the start page stays in `docs/<set>/index.md`, also when the pages are in the site. `doc-site` makes `index.mdx` of the site from it. The scaffold writes a first `index.mdx` without a lead and a hero when the source does not exist yet. `scaffold.py --meta-only` writes it again from the source. The page run of `pagecheck.py` checks the source (`--start`, default `docs/<set>/index.md`) and skips the `index.mdx` of the site.
- A foreign set can have another start page, such as `00-start.md`. `pagecheck.py` and `build_site.py` take it with a warning, or with `--start` ("Foreign set" in `set-workflow.md` of `doc-manual`). The sample start page of `doc-site` is a template in `assets/samples/<profile>/<lang>/_meta/index.md`, and `--samples` copies it to `index.md` of the sample set.
- `run.md` in the meta folder is the state file of `doc-workflow`. No checker reads it, and only `doc-workflow` writes it.

## Status

A page has `status: draft` or `status: ready`.

- A new page is a draft. The preview build of the site marks the drafts with one bar for the whole site, not a badge on each page. The release build refuses a draft (A33) and shows no draft mark.
- Only `doc-manual` sets `ready`, after the yes of the human at G-release.

## Front matter

Each page starts with flat YAML front matter: one `key: value` on each line. Leave out a field with no value. These fields are a one-way door: the site schema, the meta tags, and the checks read them.

| Field | Draft | Ready | Value |
|---|---|---|---|
| `title` | required | required | The title of the page, 60 characters or fewer |
| `description` | required | required | 100 to 160 characters |
| `type` | required | required | One type of "Page types" |
| `owner` | required | required | A person or a team |
| `last_validated` | leave out | required | The date of the G-release answer (YYYY-MM-DD) |
| `audience` | required | required | `end-user` or `developer`, then the role IDs of `plan.md` |
| `status` | required | required | `draft` or `ready` |
| `applies_to` | optional | required for a tutorial, quickstart, how-to, reference, or troubleshooting page | Product version, plan, or platform |
| `search_terms` | required on an end-user page, except start, about, and api-reference | the same | A comma list of the words that a reader types in the search |
| `reader` | optional | optional | `adult` (the default) or `child` |
| `blocked_by` | optional | optional: the release run fails while the decision is open | The ID of an open decision, for example `OPEN-3` |
| `samples_tested` | optional | optional | The CI job that runs the code samples, or `no` |
| `source_commit` | required on a translated page | the same | The commit of the source page |

The file path is the slug, so a page has no `slug` field. The page run of `pagecheck.py` checks the column Draft, and the release run the column Ready. The pre-release run (`--release --pre`) checks the column Ready, except `last_validated`: the G-release answer gives that date. The site schema accepts both columns.

## Page types

The types of a page: `start`, `tutorial`, `quickstart`, `how-to`, `process`, `explanation`, `reference`, `glossary`, `troubleshooting`, `whats-new`, `changelog`, `api-reference`, `about`, `faq`. The site adds the type `overview` for the overview page of a section. No page file has this type.

## Titles

A title has 60 characters or fewer. The tab of the site shows "<title> | <site title>". The site check A4 counts only the title part.

## Links

A link to another page of the set is the path of its `.md` file, relative to the file of the page. Examples: `../klussen/een-klus-maken.md`, and `een-klus-maken.md#stappen` in the same folder. The site rewrites such a link to the route of the page. A relative route (`../klussen/een-klus-maken/`) breaks, because the site serves each page one folder deeper than its file.

## Images

| File | Name | On the page |
|---|---|---|
| A screen crop at device scale 2 | `<name>-2x.png` | Under its step, indented: `![alt](../img/<name>-2x.png "caption")`. The site shows it at half its pixel size, with a frame and a zoom button |
| The dark crop of the same screen | `<name>-dark-2x.png` | In the same paragraph, after the light file. The site shows the file of the site theme |
| A diagram of `diagram.py` | `<name>-narrow-light.svg`, with `-narrow-dark`, `-wide-light`, and `-wide-dark` next to it | The narrow light file. The site shows the pair of the theme and the width. A diagram that is wider than the column shrinks to 86 % at most. Then its frame scrolls sideways (`overflow-x: auto`), and the image keeps a `min-width` of 86 % of its natural width. No text shows under 12 px |

- The title of an image is its caption. The first design image of a page has the caption "Voorbeeld" ("Example"). On a page for a child, it is "Zo ziet het er ongeveer uit" ("It looks about like this"). The next design images of that page have no title.
- The text in an image is in the language of the page (the column `lang` of `images.md`). A design in another language gets the words of the page with the action `replace` of `crops.py`.
- A crop has a margin of 12 CSS px around the part of the step (the default `padding` of `crops.py`). A crop for adults is 420 to 640 CSS px wide, or the full width of a phone viewport.
- A step without a screen yet has the comment `<!-- TODO: screen: <what the step shows> (OPEN-n) -->` under the step, and the page has `blocked_by`. The site shows only the text step there, with a hidden mark. `sitecheck.py --release` refuses it (A10), and the page is a draft.
- The alt text is for the reader of the page.
- A page shows each image once.
- A screen crop is 640 CSS px wide or less, so the site can show its text at full size.
- The hero image of the start page is the first image of `index.md`, with its caption.

## Example data

An end-user page has no example domain (`example.com`, `example.org`, `example.net`) in its text outside code. A manual site refuses it (A30). The release build also refuses an example domain in the site URL, the canonical link, and `og:url`.

## Contact data

An e-mail address or a phone number of a person shows on a public page only after a yes at G-contact (`gates.md`). `approvals.md` has one row for each address. `doc-manual` owns it: the help line of the start page comes from `index.md`.

While G-contact is open, the reader still gets a route. Each help line points to a place that the reader can reach now. That is a person ("Vraag het aan de ouder die Household voor jullie heeft ingesteld"), or a screen of the product with help. The about page gives the same route. It does not promise an address "later": the reader sees a gap, and nobody keeps the date (review B of run 2, PC-PROMISE).

A company name without a channel is no route either (review A of run 3). For the owner of the account, name a screen of the product with help, or the route "Een fout melden" of the about page. Never write an empty "Contact" heading, and never make up an address.

The reason: in run 1, a parent who was stuck had no next step (reviews A and B). `doc-site` adds no contact data of its own. It uses only the URLs that the human gives to the scaffold.

## Meta files that the site reads

| File | The site reads |
|---|---|
| `plan.md` | The columns of the table "Pages": `path`, `type`, `title` (the navigation label), `section` (the sidebar group). Also `reader`, `old_paths`, `translate` (the scope of the owner), `track`. With more languages, `section_<lang>` gives the group name in that language. The groups have the order of the rows. Each old path gets a redirect |
| `index.md` | The parts of the start page: the title, the description, the lead (the first paragraph), and the hero image. Also the cards under the heading "Wat wil je doen?" ("What do you want to do?"), and the help line |
| `style.md` | The decisions `pronoun`, `source_language`, and `tokens_file`, the column `banned` of the table "Terms" (the search synonyms), and `site_url` of the Design table. It also reads the site options of G-plan: `live_versions`, `latest_url`, `sdk_languages`, `markdown_actions`, and `feedback_endpoint`. With `live_versions` 2 or more, an old build shows a banner with a link to `latest_url` |
| `task-test.md` | The tables "Questions" and "Synonyms" (the search checks B16 and B17). A `gap` row has no answer page and no search words, because B16 needs a page for each search word |

- The pages of one `track` follow each other in one section. The site shows "Stap <n> van <m>" ("Step <n> of <m>") above the title of each such page. The sidebar shows the track as one numbered group. The value `no` is no track.
- The `description` of each page is also the one sentence of its card on the overview page of its section. So `doc-manual` writes a description that says what the reader finds on the page, without the name of the section.

`doc-site` writes two parts of `style.md`: the Design table, and `tokens_file` with the path of its `tokens.css`, from the root of the repository (`docs-site/tokens.css`). `doc-manual` makes the diagrams with that file. The release run compares its hash with `tokens_hash` (PC-DRIFT).

## Checks on both sides

Each rule of this file has a check of `doc-manual` and a check of `doc-site`. Both sides agree.

| Rule | `doc-manual` | `doc-site` |
|---|---|---|
| Status | PC-FM, PC-STATUS | The schema of `content.config.ts`, A33 |
| `last_validated` of a draft and of a ready page | PC-FM (release run) | The schema, A18 |
| Page types | PC-FM | The schema, A19 |
| Titles | PC-TITLE-CODE | A4 |
| Links | PC-LINK-FORM | `docs-html.mjs`, A7 |
| Image names and captions | PC-IMG | `docs-html.mjs`, A32, B18 |
| A step without a screen yet | PC-SHOT, PC-LEAK | `docs-html.mjs` (placeholder), A10 in the release check |
| Example data | PC-EXAMPLE | A30 |
| Contact data | PC-CONTACT | None: the site adds no contact data |
| Question set | PC-TASKS | B16, B17 |
| A track of pages | PC-PLAN-TRACK, PC-TRACK-NEXT | A41 |
| More live versions | PC-SINCE (`applies_to` and the version labels) | A42 |
| A diagram that is wider than its column | `diagram.py` (DG-TEXT at 86 %, DG-WIDTH, DG-LINE) | B3 of `doc-site`: the frame of the diagram scrolls, and B3 measures the text at the shown size |
