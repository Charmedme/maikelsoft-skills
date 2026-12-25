# Profiles

Read this file in step 1. It gives the profiles, the questions to ask, and the pins. The design values are in `site-rules.md`.

## Contents

- The profiles
- The static profile (no Node)
- Foreign set
- Where the profiles differ
- Navigation and start page from the set
- The questions of step 2
- The API reference page
- Pins (step 3 and Upgrade)

## The profiles

Both profiles use Starlight on Astro, with the exact pins of `assets/versions.json`. Select the profile from the doc set: `docs/_meta/manual/` gives `manual`, and `docs/_meta/developer/` gives `developer`. Ask only when the request and the repository fit both.

| Profile | Reader | Default for | `scaffold.py` |
|---|---|---|---|
| `manual` | A person who uses the product | A user manual or help centre | `--profile manual` |
| `developer` | A developer who integrates with the API, SDK, or product | Developer docs | `--profile developer` |

A project that allows no Node toolchain gets the static profile (next section). A developer site with an OpenAPI file gets the API reference page ("The API reference page").

## The static profile (no Node)

`build_site.py` needs `site_markdown.py`, `site_html.py`, `site_search.py`, `site_theme.py`, `site_build_meta.py`, `scaffold_pages.py`, `scaffold_plan.py`, `sitetokens.py`, `sitecheck_rules.py`, and `foreignset.py` in its folder, and the `assets/` folder. It writes `dist/`, `nav.json`, `sitecheck.json`, `tokens.css`, and `tokens.json` into `--out`. It replaces a `dist/` of another tool only with `--force`. For the visual review of step 7, use `--drafts` instead of `DOCS_SHOW_DRAFTS=1`.

`--samples` builds the sample manual for a visual review. Its pages, with the sample start page `index.md`, go into `sample-set/pages/` of `--out`. Its `plan.md` goes into `sample-set/meta/`. So `sitecheck.py` finds the source next to `dist/`.

`scripts/build_site.py` builds the site with the Python standard library only: no `npm install`, no `node_modules/`. Choose it only when all of these are true. Else choose Starlight, because it has more parts and an upgrade path.

- The project or the owner allows no Node toolchain, also not in the CI.
- The set has one language.
- The set has fewer than about 60 pages. Above that, the search index gets slow, and `build_site.py` gives a note.

The site has the design system of `site-rules.md`: the tokens of `sitetokens.py` (`--accent`, `--design calm|warm`), the components, light and dark, and print styles. It has no API reference page and no language switch. The developer profile gets the tokens and the type sizes, and the start page of the manual form.

| Part | Starlight profiles | Static profile |
|---|---|---|
| Sidebar, previous and next | `astro.config.mjs` and `src/nav.json` from `plan.md` | `nav.json` of the site folder, from `plan.md` of `--meta` at each build |
| Start page | `index.mdx` from `index.md` | `--start FILE`, else `index.md` of `--pages`, rendered at each build |
| Search | Pagefind | A small index with Dutch word forms (`kolommen` finds `kolom`), accents folded, and parts of compound words. It has the file names and the JavaScript API of Pagefind, so A15, B7, and B16 check it |
| Diagrams of `diagram.py` | `Figure` component | An image of `<name>-wide-light.svg` or `<name>-narrow-light.svg` becomes the picture pair, with the file of the site theme. The wide file shows when the content area has 680 px (`layout.md`, "Breakpoints"). One SVG wider than 720 px without the pair goes into a scroll box at its natural width, so its text keeps its size. B3 measures it at that width. The pair stays the first choice |
| Screen images | `docs-html.mjs` | `ds-figure--screen` for a row of `images.md` with kind `screenshot` or `mockup`. Without a row: a name with `-2x` or `@2x`, or a `screenshots/` folder. An illustration gets no screen frame, and A32 skips it |
| Fonts | npm packages | `--fonts DIR` with the woff2 files of the font pins of `versions.json` (8 files of 4 packages). The script checks the SHA-256 of `assets/versions.json`. Without `--fonts`, the site shows the fallback face |
| Draft pages | `DOCS_SHOW_DRAFTS=1` | `--drafts` |
| Track and versions | `PageTitle.astro` and `Footer.astro` | The same parts from `site_html.py`. A track has the step label "Stap 2 van 3" and a numbered sidebar group (A41). An old build has the banner (A42), and the footer has the version picker |
| Search result row | `src/pagefind-ui.mjs` | `site.js`: the path of the page (its section) above the title and the snippet (B7) |
| Section tabs (`header=tabs`) | `Header.astro` | `site_html.tabs`: one Tab stop with the arrow keys, Home, and End. With more tabs than the row holds, the row scrolls, the current tab is in view, and each side with more tabs fades |
| Layout options and density | `src/styles/structure.css` | `site.css`. The margins and gaps of the rules use the space tokens, so the option `density` changes them as in Starlight |
| Heading links | Starlight | `site_markdown.py` (A45) |
| Site under a sub-path | `base` of `astro.config.mjs` | Each root-absolute URL of the build goes under the path of `--site-url` (A43) |

To get the font files without Node, download the package archives of the font pins of `assets/versions.json` from the npm registry. Then give `--fonts fonts`. `build_site.py` checks the SHA-256 of each file:

```sh
mkdir -p fonts && cd fonts && for p in inter@5.3.2 jetbrains-mono@5.3.1 atkinson-hyperlegible-next@5.3.1 fraunces@5.3.2; do
  n=${p%@*}; mkdir -p $n && curl -fsSL "https://registry.npmjs.org/@fontsource-variable/$n/-/$n-${p#*@}.tgz" | tar -xz -C $n; done
```

`sitebrowse.py` needs `axe.min.js` for B1. Without Node, get the pin of `assets/versions.json` (here 4.14.1) from the registry, outside the repository, and give `--axe`:

```sh
curl -fsSLO https://registry.npmjs.org/axe-core/-/axe-core-4.14.1.tgz && tar -xzf axe-core-4.14.1.tgz package/axe.min.js
python3 ${CLAUDE_SKILL_DIR}/scripts/sitebrowse.py docs-site/dist --profile manual --axe package/axe.min.js
```

When `versions.json` has another pin, use that pin. The exit 3 message of `sitebrowse.py` gives the line with the current pin.

The pages use the Markdown of `doc-manual`: front matter, `:::note[In het kort]` and the 4 callouts, numbered steps, tables, code blocks with `title="..."`, and HTML blocks. A blockquote callout (`> **Let op**`, `> **Tip**`, `> **In het kort**`, `> [!NOTE]`) renders as the same callout. A component of an `.mdx` page does not render. Run `sitecheck.py` with `--source docs/<set>` and `--tokens docs-site/tokens.css`, because the site folder has no `src/`. Without `--source`, A24 and A32 do not run. The paths in `sitecheck.json` are relative to its folder, so `--out` can be in any folder.

## Foreign set

A foreign set is a doc set that `doc-manual` did not make. Part "Foreign set" of `set-workflow.md` of `doc-manual` gives its rules. `build_site.py` reads it as it is, with `foreignset.py`:

| Part of the set | What `build_site.py` does |
|---|---|
| Start page | `--start FILE`. Else `index.md`, else `00-start.md`, `start.md`, or `README.md`, with a warning |
| Front matter keys | `titel`, `beschrijving`, `eigenaar`, `gecontroleerd`, `zoektermen`, and more become the keys of the contract. The Decision `fm_map` of `style.md` (`old=new, old=new`) comes first |
| Type values | `uitleg` becomes `explanation`, `naslag` `reference`, `handleiding` `how-to`, `les` `tutorial`. The Decision `type_map` comes first. Another value gives a warning and no `doc-type` meta tag |
| Title | `title`, else the H1 with a warning. No title and no H1: exit 1 |
| Missing fields | One warning line for each field (`description`, `type`, `last_validated`, `search_terms`) with the number of pages |
| Start page without "Wat wil je doen?" | A warning and no task cards. The help line comes only from a help heading ("Hulp nodig?") |

A minimal meta folder for the checks has `style.md`, `plan.md`, and `labels.md`. A `labels.md` with an empty Labels table is valid: a manual for a command-line tool has no UI labels. A24 masks each confirmed label of `labels.md` (`mdxstrip.py --labels`).

In Check mode, these rows cannot pass on a foreign set. Report them as "not in scope", not as errors:

- The page run of `pagecheck.py`. It checks the rules of `doc-manual`, so it belongs to a Review of `doc-manual`.
- A29 without `plan.md`, and B16 and B17 without `task-test.md`.
- B14 for a start page without "Wat wil je doen?".

## Where the profiles differ

| Aspect | manual | developer |
|---|---|---|
| Body text | 18 px, line height 1.7 | 16 px, line height 1.7 |
| Line length | About 66 characters, 75 at most (`--ds-measure`, 576 px at 18 px) | About 66 characters, 75 at most (512 px at 16 px) |
| Content area | Up to the TOC column or the page padding, 960 px at most (`layout.md`) | The same |
| Start page | From `index.md`: "Wat wil je doen?" (with "u": "Wat wilt u doen?") with one card for each audience, in the first screen at 390 px | Quickstart card first, then guides, API reference, SDKs, changelog |
| Signature element | The task path: numbered circles on a 2 px line | The first call card: a request and its response in the hero |
| Page actions | Check date of a page with `status: ready`, "Klopt er iets niet?" link with `--report-url` | Last updated, edit link, copy page as Markdown |
| Extra parts | Glossary, print CSS | Code tabs, `llms.txt`, last-updated date from the Git history |

The pronoun of the Dutch start page comes from `pronoun` in `style.md`. `scaffold.py` reads it from `--meta`, or takes `--pronoun je|u`.

Two facts of the Starlight profile:
- Astro 7 renders Markdown with Sätteri, which runs no rehype plugin. `src/docs-html.mjs` of the site rewrites the built HTML after the build. It removes the HTML comments, makes the tables and the screen images, and loads the first image eager.
- `--font atkinson` stops with exit 2 until `assets/versions.json` has its pin.

## Navigation and start page from the set

`scaffold.py --meta docs/_meta/<set>` reads `plan.md` and `index.md` of the set. So the site follows the set, not the folders.

- **Sidebar.** One group for each `section` of `plan.md`, in the order of the first row of the section. The pages of a group have the order of their rows: the process order of lesson 3, not the alphabet. Each section is a group, also a section of one page, so no link stands on the top level without a heading. With more than 12 pages, only the group of the current page is open.
- **Overview pages.** A group of 2 or more pages gets an overview page at the folder of its pages (`/kinderen/`). A page of the set at that route replaces it. On the overview of a section for a child, each card shows the first screen image of its page, else the icon. The breadcrumb links the group to it, and "Alle onderwerpen" on the start page too. `src/nav.json` keeps the route, the colour, and the icon of each section.
- **Readers.** A section with `reader: child` ("Voor kinderen") is a group of its own. `src/nav.json` names it, and previous and next stay inside the pages of one reader.
- **New pages.** A link of `plan.md` without a page yet gets no sidebar entry. After a change of `plan.md`, `index.md`, or the Terms of `style.md`, run `scaffold.py --meta-only`. It keeps the fixes of the site.
- **Start page.** `index.md` gives the title, the lead line, the hero image, one card for each audience with its tasks, and the help line (`site-rules.md`, section 8). Without `index.md`, the cards come from the how-to pages of `plan.md`.
- **Tracks and versions.** `src/nav.json` gets the step of each page of a track (`tracks`). The sidebar shows the step number in front of each page of the track. An old build gets `version` in `src/nav.json` and `sitecheck.json`: `live_versions` is 2 or more, and `latest_url` is another build than `--site-url`.
- **Version picker.** With `live_versions` 2 or more, the key `version_links` of `style.md` gives the build of each live version: `2.0 https://docs.example.com/, 1.0 https://docs.example.com/1.0/`. The footer of each page lists these links, and the version of this build is bold. Each version is a build of its own at its own URL.
- **Checks.** `sitecheck.json` gets `plan`, `task_test`, and the screenshot `templates`. A29 checks the sidebar order, and B16 checks the search words.

Without `plan.md`, the scaffold makes one group for each section folder that has pages, in the order below.

| Profile | Folders (Dutch source) | Folders (English source) |
|---|---|---|
| `manual` | zo-werkt-het, aan-de-slag, processen, taken, beheer, naslag, problemen-oplossen, wat-is-er-nieuw, over | how-it-works, get-started, processes, tasks, administration, reference, troubleshooting, whats-new, about |
| `developer` | aan-de-slag, concepten, handleidingen, api-naslag, sdks, fouten-en-limieten, wijzigingen, migratiehandleidingen, ondersteuning | get-started, concepts, guides, api-reference, sdks, errors-and-limits, changelog, migration-guides, support |

## The questions of step 2

Ask the open questions in one message, each with the recommended answer. Take an answer that `style.md` already has, and do not ask it again. In a run of `doc-workflow`, the owner answers the site options at G-plan (`run-steps.md` of `doc-workflow`). Read these answers in `style.md` and `plan.md`, and do not ask them again. Write the answers in the Design table of `docs/_meta/<set>/style.md`, and the other answers in the report.

| Question | Recommended answer | Goes to |
|---|---|---|
| Profile | From the meta folder of the set | `profile` in Design, `--profile` |
| Languages and the source language | `languages` and `source_language` of `style.md` | `--lang nl|en|both`, `--source` |
| Dutch pronoun | `pronoun` of `style.md`, else `je` | `--pronoun` |
| Public or internal | Public | The report: an internal site needs a host with sign-in, which the person sets up at the deploy |
| Versions | One version (`live_versions` 1). Versions only when two major versions are live. Then `latest_url` names the build of the newest version, and `version_links` the build of each version | `live_versions`, `latest_url`, and `version_links` in Decisions. An old build shows the banner (A42), and each build the version picker |
| Tracks | A track for 3 tutorials or more in a row in one section, unless the owner says no | The report, for `doc-manual`: `plan.md` belongs to `doc-manual`. In a `doc-workflow` run, G-plan has the answer. The site shows "Stap 2 van 3" (A41) |
| Overview cards | One sentence for each child page, and a count on a group of 5 pages or more. No question: the descriptions of the pages give the text | The descriptions in the front matter (A40) |
| Code tabs, Markdown actions, feedback | `sdk_languages` for developer docs with SDK pages, `markdown_actions` `yes` for developer docs, `feedback_endpoint` `none` | Decisions of `style.md`. A vote needs an endpoint on the host of the site (A27) |
| Brand colour | The accent of `DESIGN.md` or `tokens.json`, else #1F4FD1 | `accent` in Design, `--accent` |
| Font | Inter. Atkinson Hyperlegible Next for readers with low vision. A brand font without a pin: the font of the design profile, and the brand font goes into the report as an upgrade candidate | `font` in Design, `--font` |
| Design profile | `warm` for an app for families or consumers, else `calm` (`site-rules.md`, section 6a) | `design` in Design, `--design` |
| Analytics | None | `analytics` in Design. A tool for analytics is a request to another host (A27), so it needs a decision of the owner |
| Who approves the design | The owner of the doc set | The G-design row of `approvals.md` |
| Site URL | From the repository or the deploy settings. Without an answer, write `open`: the scaffold uses an example URL, and `sitecheck.py --release` stops the release until the real URL is there (A30) | `site_url` in Design, `--site-url` |
| Version, owner, error report link, edit link | From the repository. Give no value that the sources do not have: the site then shows no such field | `--version`, `--owner`, `--report-url`, `--repo-url` |

## The API reference page

The profile `developer` gets this page when you give `scaffold.py --openapi <file>`. Scalar renders the OpenAPI file (3.0, 3.1, or 3.2) inside the Starlight page shell. So the page keeps the header, the sidebar, the language switch, and the theme. The route is `/reference/api/`, and `/<lang>/reference/api/` for the second language. The sidebar group of the API reference starts with the link "All endpoints" ("Alle endpoints"), and the start page links to the page.

| Part | What it does |
|---|---|
| `src/components/ApiReference.astro` | Mounts Scalar with `StarlightPage`. Scalar has no own sidebar, search, dark mode switch, telemetry, MCP link, or proxy (`proxyUrl` is empty). A script sets the Scalar mode class from `data-theme` |
| `src/styles/scalar.css` | Gives each Scalar variable a site token. `--scalar-color-1` and `-2` are `text` and `muted`. `--scalar-background-1` and `-2` are `bg` and `surface`. `--scalar-color-accent` is `accent`. The fonts are Inter and JetBrains Mono, and `--scalar-radius` is 6 px. The file has no own colour |
| `scripts/copy-scalar.mjs` | Runs before `astro dev` and `astro build`. Copies the build of `@scalar/api-reference` and the OpenAPI file to `public/`. The OpenAPI file stays where it is, and the page shows the contract of the last build |
| `sitecheck.json` | A1 (Scalar writes its own h1) and A15 (the page is not in the search index) exclude the route. `js_kb_routes` gives the route an A17 budget of 3740 KB: the 3396 KB that P8 measured, plus 10% |

The page makes no request to another host: the Scalar build, the fonts, and the OpenAPI file come from the site. The try-it button sends a request to the servers of the OpenAPI file. Each such server needs a row with `sandbox` yes in "Try-it servers" of `style.md`. `oascheck.py --style` of `doc-manual` checks this.

The page is not in the site search, because Scalar renders it in the browser. When the reference must be in the search, the fallback is `starlight-openapi`, with its pin in `versions.json`.

## Pins (step 3 and Upgrade)

`assets/versions.json` has the exact version, the URL, and the fetch date of each package, tool, and CI action. The scaffold writes these pins into `package.json` and the workflows. Do not change `versions.json` of the skill. An upgrade changes the pins of one site.

1. For each npm package of the profile, run `npm view <name> version`. It gives the latest version, as `https://registry.npmjs.org/<name>/latest` does. For a tool or an action, fetch the URL of `versions.json` with `WebFetch`.
2. Write a Pins table in the report: package, pin, latest version, source, and date.
3. Keep each pin in Set up mode. A newer version is a candidate for the Upgrade mode.

In Upgrade mode, for each package to upgrade:

1. Fetch the release notes. Write the breaking changes and the URL in the report.
2. Ask G-upgrade for the package, with the old and the new version.
3. After yes, set the exact new version in `package.json` of the site. Run `npm install` (the person approves the command) and `npm run build`. The build runs `check-i18n.mjs`, which finds a renamed UI key.
4. Run step 6 and step 7 again, because a new Starlight version can change the look.
